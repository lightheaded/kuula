from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Segment:
    """A stretch of transcribed speech with timing, before speaker assignment."""

    start: float
    end: float
    text: str


@dataclass
class SpeakerTurn:
    """A stretch of audio attributed to one speaker by the diarizer."""

    start: float
    end: float
    speaker: str


@dataclass
class TranscriptTurn:
    """A merged, speaker-attributed block of consecutive speech."""

    start: float
    end: float
    speaker: str
    text: str


@dataclass
class Transcript:
    turns: list[TranscriptTurn]
    language: str | None
    engine: str
    model: str
    diarizer: str | None
    source: str
    duration: float | None
    metadata: dict = field(default_factory=dict)
