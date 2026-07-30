from __future__ import annotations

from pathlib import Path
from typing import Callable

from ..config import PARAKEET_MODEL
from ..types import Segment


class ParakeetEngine:
    name = "parakeet-mlx"

    def __init__(self, model: str | None = None, progress: Callable[[str], None] | None = None):
        self.model = model or PARAKEET_MODEL
        self._progress = progress
        self._loaded = None

    def _load(self):
        if self._loaded is None:
            if self._progress:
                self._progress(f"Loading {self.model}...")
            from parakeet_mlx import from_pretrained

            self._loaded = from_pretrained(self.model)
        return self._loaded

    def transcribe(self, wav: Path, language: str | None) -> tuple[list[Segment], str | None]:
        model = self._load()
        if self._progress:
            self._progress("Transcribing (parakeet)...")
        # Encoding a long file in one pass exhausts Metal buffer limits;
        # 2-minute chunks with the default 15 s overlap stay well within them.
        result = model.transcribe(wav, chunk_duration=120.0)
        segments = [
            Segment(start=s.start, end=s.end, text=s.text)
            for s in result.sentences
            if s.text.strip()
        ]
        # parakeet v3 auto-detects language but does not report it
        return segments, language if language not in (None, "auto") else None
