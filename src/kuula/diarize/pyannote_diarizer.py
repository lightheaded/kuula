from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

from ..types import SpeakerTurn

MODEL = "pyannote/speaker-diarization-community-1"


class PyannoteMissingError(RuntimeError):
    pass


class PyannoteDiarizer:
    name = "pyannote"

    def __init__(self, progress: Callable[[str], None] | None = None):
        self._progress = progress

    def diarize(self, wav: Path, num_speakers: int | None) -> list[SpeakerTurn]:
        token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
        if not token:
            raise PyannoteMissingError(
                f"The pyannote diarizer uses {MODEL}, which is gated on Hugging Face.\n"
                "1. Create a free account and accept the model terms at\n"
                f"   https://huggingface.co/{MODEL}\n"
                "2. Create a read token at https://huggingface.co/settings/tokens\n"
                "3. Export it:  export HF_TOKEN=...\n"
            )
        try:
            from pyannote.audio import Pipeline
        except ImportError as exc:
            raise PyannoteMissingError(
                "pyannote is not installed. Install kuula with the pyannote extra:\n"
                "  uv tool install 'kuula[pyannote]'"
            ) from exc

        if self._progress:
            self._progress("Diarizing (pyannote community-1)...")
        pipeline = Pipeline.from_pretrained(MODEL, token=token)
        kwargs = {"num_speakers": num_speakers} if num_speakers else {}
        annotation = pipeline(str(wav), **kwargs)
        turns = [
            SpeakerTurn(start=segment.start, end=segment.end, speaker=str(label))
            for segment, _, label in annotation.itertracks(yield_label=True)
        ]
        turns.sort(key=lambda t: t.start)
        return turns
