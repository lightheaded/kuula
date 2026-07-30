from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol

from ..types import Segment


class Engine(Protocol):
    name: str
    model: str

    def transcribe(self, wav: Path, language: str | None) -> tuple[list[Segment], str | None]:
        ...


def pick_engine(
    lang: str,
    engine: str,
    model_override: str | None,
    progress: Callable[[str], None] | None = None,
) -> "Engine":
    """Choose an engine for the requested language.

    et                -> whisper with the TalTech Estonian verbatim model
    everything else   -> whisper large-v3-turbo (lightly normalised output)
    --engine parakeet -> opt-in faster engine, fully verbatim output
    """
    from .parakeet import ParakeetEngine
    from .whisper_mlx import WhisperEngine

    if engine == "parakeet":
        return ParakeetEngine(model_override, progress)
    if engine == "whisper":
        return WhisperEngine.for_language(lang, model_override, progress)

    # engine == "auto"
    if model_override:
        raise ValueError("--model requires an explicit --engine (parakeet or whisper)")
    return WhisperEngine.for_language(lang, None, progress)
