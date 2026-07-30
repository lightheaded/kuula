"""Convert a Hugging Face transformers-format Whisper checkpoint to MLX format.

Adapted from ml-explore/mlx-examples whisper/convert.py
(MIT License, Copyright © 2023-2024 Apple Inc.).
Only the safetensors path is supported, which keeps the conversion torch-free.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .config import CONVERTED_MODELS_DIR


def _hf_to_pt(weights: dict, config: dict) -> tuple[dict, dict]:
    dims = {
        "n_mels": config["num_mel_bins"],
        "n_audio_ctx": config["max_source_positions"],
        "n_audio_state": config["d_model"],
        "n_audio_head": config["encoder_attention_heads"],
        "n_audio_layer": config["encoder_layers"],
        "n_vocab": config["vocab_size"],
        "n_text_ctx": config["max_target_positions"],
        "n_text_state": config["d_model"],
        "n_text_head": config["decoder_attention_heads"],
        "n_text_layer": config["decoder_layers"],
    }

    def remap(k: str) -> str:
        k = k.replace("model.", "")
        k = k.replace(".layers", ".blocks")
        k = k.replace(".self_attn", ".attn")
        k = k.replace(".attn_layer_norm", ".attn_ln")
        k = k.replace(".encoder_attn.", ".cross_attn.")
        k = k.replace(".encoder_attn_layer_norm", ".cross_attn_ln")
        k = k.replace(".final_layer_norm", ".mlp_ln")
        k = k.replace(".q_proj", ".query")
        k = k.replace(".k_proj", ".key")
        k = k.replace(".v_proj", ".value")
        k = k.replace(".out_proj", ".out")
        k = k.replace(".fc1", ".mlp1")
        k = k.replace(".fc2", ".mlp2")
        k = k.replace("embed_positions.weight", "positional_embedding")
        k = k.replace("decoder.embed_tokens", "decoder.token_embedding")
        k = k.replace("encoder.layer_norm", "encoder.ln_post")
        k = k.replace("decoder.layer_norm", "decoder.ln")
        return k

    weights.pop("proj_out.weight", None)
    weights = {remap(k): v for k, v in weights.items()}
    return weights, dims


def converted_path(hf_repo: str) -> Path:
    return CONVERTED_MODELS_DIR / (hf_repo.replace("/", "--") + "-mlx")


def ensure_converted(hf_repo: str, progress=None) -> Path:
    """Download an HF-format Whisper checkpoint and convert it to MLX format,
    cached under ~/.cache/kuula/models. Returns the MLX model directory."""
    target = converted_path(hf_repo)
    if (target / "weights.safetensors").exists() and (target / "config.json").exists():
        return target

    import mlx.core as mx
    from huggingface_hub import snapshot_download
    from mlx_whisper.whisper import ModelDimensions, Whisper

    if progress:
        progress(f"Downloading {hf_repo} from Hugging Face...")
    snapshot = Path(
        snapshot_download(
            repo_id=hf_repo,
            allow_patterns=["*.json", "model.safetensors", "*.txt"],
        )
    )
    safetensors = snapshot / "model.safetensors"
    if not safetensors.exists():
        raise RuntimeError(
            f"{hf_repo} has no model.safetensors; kuula can only convert "
            "safetensors-format Whisper checkpoints."
        )

    if progress:
        progress(f"Converting {hf_repo} to MLX format (one-time)...")
    weights = mx.load(str(safetensors))
    with open(snapshot / "config.json") as fp:
        config = json.load(fp)
    weights, dims = _hf_to_pt(weights, config)
    weights.pop("encoder.positional_embedding", None)

    dtype = mx.float16

    def remap_value(key, value):
        if "conv" in key and value.ndim == 3:
            value = value.swapaxes(1, 2)
        return key, value.astype(dtype)

    weights = dict(remap_value(k, v) for k, v in weights.items())

    model = Whisper(ModelDimensions(**dims), dtype)
    model.load_weights(list(weights.items()), strict=False)

    from mlx.utils import tree_flatten

    out_weights = dict(tree_flatten(model.parameters()))
    target.mkdir(parents=True, exist_ok=True)
    # mlx_whisper.load_models looks for weights.safetensors, not model.safetensors
    mx.save_safetensors(str(target / "weights.safetensors"), out_weights)
    out_config = asdict(model.dims)
    out_config["model_type"] = "whisper"
    with open(target / "config.json", "w") as fp:
        json.dump(out_config, fp, indent=4)
    if progress:
        progress(f"Converted model cached at {target}")
    return target
