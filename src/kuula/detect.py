from __future__ import annotations

import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Callable

LID_MODEL = "mlx-community/whisper-base-mlx"
WINDOW_SECONDS = 20


def detect_language(
    wav: Path,
    duration: float | None,
    progress: Callable[[str], None] | None = None,
) -> str | None:
    """Probe up to three windows spread through the file with a small Whisper
    model and majority-vote the language. Estonian wins ties: mixed ET/EN
    meetings transcribe far better on the Estonian model, which keeps embedded
    English intact, than the other way round."""
    import mlx_whisper

    if progress:
        progress("Detecting language...")

    total = duration or 60.0
    if total <= WINDOW_SECONDS:
        offsets = [0.0]
    else:
        offsets = [total * f for f in (0.1, 0.45, 0.8)]

    votes: list[str] = []
    with tempfile.TemporaryDirectory(prefix="kuula-lid-") as tmp:
        for i, offset in enumerate(offsets):
            clip = Path(tmp) / f"clip{i}.wav"
            result = subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-ss", str(offset), "-t", str(WINDOW_SECONDS),
                    "-i", str(wav), "-ac", "1", "-ar", "16000", str(clip),
                ],
                capture_output=True,
            )
            if result.returncode != 0 or not clip.exists():
                continue
            out = mlx_whisper.transcribe(
                str(clip), path_or_hf_repo=LID_MODEL, verbose=None
            )
            lang = out.get("language")
            if lang:
                votes.append(lang)

    if not votes:
        return None
    if "et" in votes:
        detected = "et"
    else:
        detected = Counter(votes).most_common(1)[0][0]
    if progress:
        progress(f"Detected language: {detected}")
    return detected
