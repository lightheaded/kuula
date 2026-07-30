from __future__ import annotations

from pathlib import Path
from typing import Callable

from ..config import WHISPER_ET_SOURCE, WHISPER_MULTILINGUAL_MODEL
from ..types import Segment


class WhisperEngine:
    name = "mlx-whisper"

    def __init__(self, model: str, language: str | None, progress: Callable[[str], None] | None = None):
        self.model = model
        self.language = language
        self._progress = progress

    @classmethod
    def for_language(
        cls,
        lang: str,
        model_override: str | None,
        progress: Callable[[str], None] | None = None,
    ) -> "WhisperEngine":
        language = None if lang == "auto" else lang
        if model_override:
            return cls(model_override, language, progress)
        if lang == "et":
            return cls(WHISPER_ET_SOURCE, "et", progress)
        return cls(WHISPER_MULTILINGUAL_MODEL, language, progress)

    def _resolve_model(self) -> str:
        """HF transformers-format checkpoints (like TalTech's) are converted
        to MLX format once and cached; MLX-native repos pass straight through."""
        if self.model == WHISPER_ET_SOURCE or self._needs_conversion(self.model):
            from ..convert import ensure_converted

            return str(ensure_converted(self.model, self._progress))
        return self.model

    @staticmethod
    def _needs_conversion(model: str) -> bool:
        if Path(model).expanduser().exists():
            return False
        if model.startswith("mlx-community/"):
            return False
        try:
            from huggingface_hub import HfApi

            files = {f.rfilename for f in HfApi().list_repo_tree(model, recursive=False)}
            # MLX-format repos have weights.npz or a top-level config with model_type
            return "weights.npz" not in files and "generation_config.json" in files
        except Exception:
            return False

    def transcribe(self, wav: Path, language: str | None) -> tuple[list[Segment], str | None]:
        import mlx_whisper

        model_path = self._resolve_model()
        if self._progress:
            self._progress("Transcribing (whisper)...")
        result = mlx_whisper.transcribe(
            str(wav),
            path_or_hf_repo=model_path,
            language=self.language or (None if language in (None, "auto") else language),
            verbose=None,
        )
        segments = [
            Segment(start=s["start"], end=s["end"], text=s["text"])
            for s in result.get("segments", [])
            if s.get("text", "").strip()
        ]
        return segments, result.get("language") or self.language
