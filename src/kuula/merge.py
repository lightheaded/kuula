from __future__ import annotations

from .types import Segment, SpeakerTurn, TranscriptTurn


def _overlap(a_start: float, a_end: float, b_start: float, b_end: float) -> float:
    return max(0.0, min(a_end, b_end) - max(a_start, b_start))


def assign_speakers(
    segments: list[Segment],
    speaker_turns: list[SpeakerTurn],
) -> list[TranscriptTurn]:
    """Assign each ASR segment the speaker with the largest temporal overlap,
    then collapse consecutive same-speaker segments into turns."""
    labelled: list[tuple[Segment, str]] = []
    for seg in segments:
        best_speaker = None
        best_overlap = 0.0
        for turn in speaker_turns:
            ov = _overlap(seg.start, seg.end, turn.start, turn.end)
            if ov > best_overlap:
                best_overlap = ov
                best_speaker = turn.speaker
        if best_speaker is None and speaker_turns:
            # No overlap at all (e.g. diarizer VAD missed it): use nearest turn
            best_speaker = min(
                speaker_turns,
                key=lambda t: min(abs(t.start - seg.end), abs(seg.start - t.end)),
            ).speaker
        labelled.append((seg, best_speaker or "Speaker 1"))

    turns: list[TranscriptTurn] = []
    for seg, speaker in labelled:
        text = seg.text.strip()
        if not text:
            continue
        if turns and turns[-1].speaker == speaker:
            turns[-1].text += " " + text
            turns[-1].end = seg.end
        else:
            turns.append(TranscriptTurn(seg.start, seg.end, speaker, text))
    return turns


def single_speaker(segments: list[Segment]) -> list[TranscriptTurn]:
    """No diarization: one turn per contiguous block, single unnamed speaker."""
    turns: list[TranscriptTurn] = []
    for seg in segments:
        text = seg.text.strip()
        if not text:
            continue
        if turns:
            turns[-1].text += " " + text
            turns[-1].end = seg.end
        else:
            turns.append(TranscriptTurn(seg.start, seg.end, "Speaker 1", text))
    return turns


def renumber_speakers(turns: list[TranscriptTurn]) -> list[TranscriptTurn]:
    """Rename raw diarizer labels to Speaker 1..N in order of first appearance."""
    mapping: dict[str, str] = {}
    for turn in turns:
        if turn.speaker not in mapping:
            mapping[turn.speaker] = f"Speaker {len(mapping) + 1}"
    for turn in turns:
        turn.speaker = mapping[turn.speaker]
    return turns
