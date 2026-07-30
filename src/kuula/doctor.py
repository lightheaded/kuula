from __future__ import annotations

import importlib.util
import os
import platform
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from .config import (
    PARAKEET_MODEL,
    VOICE_MEMOS_DIR,
    WHISPER_ET_SOURCE,
    WHISPER_MULTILINGUAL_MODEL,
)
from .convert import converted_path


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    hint: str | None = None
    required: bool = True


def _hf_model_cached(repo: str) -> bool:
    hub = Path(os.environ.get("HF_HOME", "~/.cache/huggingface")).expanduser() / "hub"
    return (hub / f"models--{repo.replace('/', '--')}").exists()


def run_checks() -> list[Check]:
    checks: list[Check] = []

    is_arm_mac = platform.system() == "Darwin" and platform.machine() == "arm64"
    checks.append(
        Check(
            "Apple Silicon Mac",
            is_arm_mac,
            f"{platform.system()} {platform.machine()}",
            None if is_arm_mac else "kuula's MLX engines need an Apple Silicon Mac.",
        )
    )

    py_ok = (3, 11) <= sys.version_info[:2] <= (3, 13)
    checks.append(
        Check(
            "Python 3.11-3.13",
            py_ok,
            platform.python_version(),
            None if py_ok else "Install with a supported Python, e.g. uv tool install --python 3.13 kuula",
        )
    )

    ffmpeg_ok = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
    checks.append(
        Check(
            "ffmpeg",
            ffmpeg_ok,
            shutil.which("ffmpeg") or "not found",
            None if ffmpeg_ok else "brew install ffmpeg",
        )
    )

    for module in ("mlx", "parakeet_mlx", "mlx_whisper", "senko"):
        present = importlib.util.find_spec(module) is not None
        checks.append(
            Check(
                f"python package: {module}",
                present,
                "installed" if present else "missing",
                None if present else "Reinstall kuula (its dependencies are broken).",
            )
        )

    whisper_cached = _hf_model_cached(WHISPER_MULTILINGUAL_MODEL)
    checks.append(
        Check(
            "whisper model downloaded",
            whisper_cached,
            WHISPER_MULTILINGUAL_MODEL,
            None if whisper_cached else "Downloads automatically on first run, or run: kuula setup",
            required=False,
        )
    )

    parakeet_cached = _hf_model_cached(PARAKEET_MODEL)
    checks.append(
        Check(
            "parakeet model (optional fast engine)",
            parakeet_cached,
            PARAKEET_MODEL,
            None if parakeet_cached else "Only needed for --engine parakeet; kuula setup offers it.",
            required=False,
        )
    )

    et_converted = (converted_path(WHISPER_ET_SOURCE) / "weights.safetensors").exists()
    checks.append(
        Check(
            "Estonian model converted",
            et_converted,
            WHISPER_ET_SOURCE,
            None if et_converted else "Converts automatically on first --lang et run, or run: kuula setup",
            required=False,
        )
    )

    memos_ok = VOICE_MEMOS_DIR.exists() and os.access(VOICE_MEMOS_DIR, os.R_OK)
    checks.append(
        Check(
            "Voice Memos folder readable",
            memos_ok,
            str(VOICE_MEMOS_DIR),
            None
            if memos_ok
            else "Grant Full Disk Access to your terminal app: System Settings -> "
            "Privacy & Security -> Full Disk Access. Needed only for `kuula memos`.",
            required=False,
        )
    )

    pyannote_installed = importlib.util.find_spec("pyannote") is not None
    token_present = bool(os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN"))
    checks.append(
        Check(
            "pyannote diarizer (optional)",
            pyannote_installed and token_present,
            "installed, token set"
            if (pyannote_installed and token_present)
            else ("installed, HF_TOKEN missing" if pyannote_installed else "not installed"),
            None
            if (pyannote_installed and token_present)
            else "Optional accuracy upgrade; senko works without it. See README for setup.",
            required=False,
        )
    )

    return checks
