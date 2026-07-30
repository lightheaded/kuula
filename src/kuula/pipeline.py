from __future__ import annotations

import shutil
from pathlib import Path
from typing import Callable

from .audio import probe_duration, to_wav
from .diarize import get_diarizer
from .engines import pick_engine
from .merge import assign_speakers, renumber_speakers, single_speaker
from .types import Transcript


def transcribe_file(
    path: Path,
    lang: str = "auto",
    engine: str = "auto",
    model: str | None = None,
    diarizer: str = "senko",
    num_speakers: int | None = None,
    progress: Callable[[str], None] | None = None,
) -> Transcript:
    path = path.expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(path)

    dia = get_diarizer(diarizer, progress)

    duration = probe_duration(path)
    wav = to_wav(path)
    try:
        if lang == "auto" and engine == "auto" and model is None:
            from .detect import detect_language

            detected = detect_language(wav, duration, progress)
            if detected:
                lang = detected
        eng = pick_engine(lang, engine, model, progress)
        segments, detected_lang = eng.transcribe(wav, lang)
        if dia is not None:
            speaker_turns = dia.diarize(wav, num_speakers)
        else:
            speaker_turns = []
    finally:
        shutil.rmtree(wav.parent, ignore_errors=True)

    if speaker_turns:
        turns = renumber_speakers(assign_speakers(segments, speaker_turns))
    else:
        turns = single_speaker(segments)

    return Transcript(
        turns=turns,
        language=detected_lang,
        engine=eng.name,
        model=eng.model,
        diarizer=dia.name if dia else None,
        source=str(path),
        duration=duration,
    )
