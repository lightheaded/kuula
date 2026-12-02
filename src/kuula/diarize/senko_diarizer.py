from __future__ import annotations

from pathlib import Path
from typing import Callable

from ..types import SpeakerTurn


def import_senko():
    """Import senko without letting it force numba caching onto pynndescent.

    On import, senko replaces ``numba.njit`` with a wrapper that sets
    ``cache=True`` on every function decorated after that point. pynndescent
    marks the functions that take a distance function as an argument with
    ``cache=False``, because numba cannot cache them reliably: each process
    adds a new index entry keyed on the dispatcher type, and once one entry
    no longer pickles, every later cache save fails with
    ``ReferenceError: underlying object has vanished``.

    Importing pynndescent and umap first decorates their functions with the
    real ``numba.njit``, so their own cache flags apply. senko's own functions
    keep the disk cache.
    """
    import pynndescent  # noqa: F401
    import umap  # noqa: F401
    import senko

    return senko


class SenkoDiarizer:
    name = "senko"

    def __init__(self, progress: Callable[[str], None] | None = None):
        self._progress = progress

    def diarize(self, wav: Path, num_speakers: int | None) -> list[SpeakerTurn]:
        if self._progress:
            self._progress("Diarizing (senko)...")
        senko = import_senko()

        diarizer = senko.Diarizer(quiet=True)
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
