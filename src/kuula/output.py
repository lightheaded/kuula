from __future__ import annotations

import json
from datetime import datetime, timezone

from . import __version__
from .types import Transcript

FORMATS = ("md", "txt", "srt", "vtt", "json")


def _clock(seconds: float) -> str:
    """03:12 under an hour, 1:03:12 above."""
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _vtt_time(seconds: float) -> str:
    return _srt_time(seconds).replace(",", ".")


def render(transcript: Transcript, fmt: str, frontmatter: bool = True) -> str:
    if fmt == "md":
        return _render_md(transcript, frontmatter)
    if fmt == "txt":
        return _render_md(transcript, frontmatter=False)
    if fmt == "srt":
        return _render_srt(transcript)
    if fmt == "vtt":
        return _render_vtt(transcript)
    if fmt == "json":
        return _render_json(transcript)
    raise ValueError(f"Unknown format: {fmt}. Choose from {', '.join(FORMATS)}")


def _render_md(transcript: Transcript, frontmatter: bool) -> str:
    lines: list[str] = []
    if frontmatter:
        lines.append("---")
        lines.append(f"source: {json.dumps(transcript.source, ensure_ascii=False)}")
        if transcript.duration is not None:
            lines.append(f"duration: {_clock(transcript.duration)}")
        if transcript.language:
            lines.append(f"language: {transcript.language}")
        lines.append(f"engine: {transcript.engine}")
        lines.append(f"model: {transcript.model}")
        if transcript.diarizer:
            lines.append(f"diarizer: {transcript.diarizer}")
        stamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        lines.append(f"generated: {stamp}")
        lines.append(f"generator: kuula {__version__}")
        lines.append("---")
        lines.append("")
    for turn in transcript.turns:
        lines.append(f"{turn.speaker} ({_clock(turn.start)}): {turn.text}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _render_srt(transcript: Transcript) -> str:
    blocks = []
    for i, turn in enumerate(transcript.turns, 1):
        blocks.append(
            f"{i}\n{_srt_time(turn.start)} --> {_srt_time(turn.end)}\n"
            f"{turn.speaker}: {turn.text}\n"
        )
    return "\n".join(blocks)


def _render_vtt(transcript: Transcript) -> str:
    blocks = ["WEBVTT", ""]
    for turn in transcript.turns:
        blocks.append(
            f"{_vtt_time(turn.start)} --> {_vtt_time(turn.end)}\n"
            f"<v {turn.speaker}>{turn.text}"
        )
        blocks.append("")
    return "\n".join(blocks)


def _render_json(transcript: Transcript) -> str:
    payload = {
        "source": transcript.source,
        "duration": transcript.duration,
        "language": transcript.language,
        "engine": transcript.engine,
        "model": transcript.model,
        "diarizer": transcript.diarizer,
        "generator": f"kuula {__version__}",
        "turns": [
            {
                "start": round(t.start, 3),
                "end": round(t.end, 3),
                "speaker": t.speaker,
                "text": t.text,
            }
            for t in transcript.turns
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
