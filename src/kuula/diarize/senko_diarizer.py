from __future__ import annotations

from pathlib import Path
from typing import Callable

from ..types import SpeakerTurn


class SenkoDiarizer:
    name = "senko"

    def __init__(self, progress: Callable[[str], None] | None = None):
        self._progress = progress

    def diarize(self, wav: Path, num_speakers: int | None) -> list[SpeakerTurn]:
        if self._progress:
            self._progress("Diarizing (senko)...")
        from senko import Diarizer

        diarizer = Diarizer(quiet=True)
        result = diarizer.diarize(str(wav))
        if not result:
            return []
        return [
            SpeakerTurn(
                start=float(seg["start"]),
                end=float(seg["end"]),
                speaker=str(seg["speaker"]),
            )
            for seg in result["merged_segments"]
        ]
