from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol

from ..types import SpeakerTurn

DIARIZERS = ("senko", "pyannote", "none")


class Diarizer(Protocol):
    name: str

    def diarize(self, wav: Path, num_speakers: int | None) -> list[SpeakerTurn]:
        ...


def get_diarizer(name: str, progress: Callable[[str], None] | None = None) -> "Diarizer | None":
    if name == "none":
        return None
    if name == "senko":
        from .senko_diarizer import SenkoDiarizer

        return SenkoDiarizer(progress)
    if name == "pyannote":
        from .pyannote_diarizer import PyannoteDiarizer

        return PyannoteDiarizer(progress)
    raise ValueError(f"Unknown diarizer: {name}. Choose from {', '.join(DIARIZERS)}")
