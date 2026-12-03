---
name: kuula
description: Transcribe and diarize audio locally with the kuula CLI - Voice Memos recordings, meeting audio, or any audio/video file, in Estonian, English and 20+ other languages. Use when the user asks to "transcribe" a recording, memo, voice note, meeting or audio file, wants speaker-labelled (diarized) text from audio, or asks what was said in a recording. Not for Zoom cloud recordings that already have transcripts.
user-invocable: true
---

# kuula - local diarized transcription

kuula is a local speech-to-text CLI for Apple Silicon Macs. Everything runs on-device; no audio leaves the machine. It auto-detects the language (with a dedicated high-accuracy Estonian model) and labels speakers.

## Commands

```sh
kuula memos                    # list Voice Memos recordings (newest first)
kuula memos --latest           # transcribe the newest recording
kuula memos "title fragment"   # transcribe by case-insensitive title match
kuula transcribe FILE...       # transcribe any audio/video file
kuula FILE                     # same thing, shorthand
kuula doctor                   # diagnose the installation
kuula setup                    # interactive first-run setup
```

Voice Memos transcripts land in `~/Downloads`; file transcripts land next to the input. Override with `-o DIR_OR_FILE`. Use `--stdout` to print instead of writing a file.

## Key options

| Option | Values | Notes |
|---|---|---|
| `--lang, -l` | `auto` (default), `et`, `en`, ISO 639-1 | `auto` probes the audio and routes Estonian to the TalTech verbatim model. Force `-l et` for mixed Estonian/English meetings if detection guessed wrong. |
| `--diarizer, -d` | `senko` (default), `pyannote`, `none` | `pyannote` is higher accuracy but needs the `[pyannote]` extra + `HF_TOKEN`. `none` skips speaker labels (faster). |
| `--engine` | `auto`, `parakeet`, `whisper` | Default is whisper (lightly normalised, reads well). `parakeet` is faster and fully verbatim (fillers kept), English + 24 European languages. |
| `--speakers, -s` | integer | Hint for pyannote when the speaker count is known. |
| `--format, -f` | `md` (default), `txt`, `srt`, `vtt`, `json` | `json` is best for programmatic post-processing. |
| `--no-frontmatter` | | Drop the YAML provenance header from md output. |

## Workflow guidance

- **Finding a recording**: run `kuula memos` first and match on the title/date the user mentioned. If several match, use the listed titles to pick, then re-run with an exact-enough fragment or `--latest`.
- **A memo "in iCloud"**: kuula will say so; the user must open Voice Memos and click the recording once to download it, then retry.
- **Long recordings**: roughly 8-10x real time on an M-series Pro; a 1 h meeting takes 6-8 min. Warn the user, run it in the background, and check the output file afterwards.
- **Post-processing**: transcript turns look like `Speaker 1 (03:12): text`. Speaker labels are per-file (Speaker 1 = first to talk). When summarising, map speakers to names from context (who runs the meeting, who is named in the title) and say the mapping is inferred.
- **Finishing the job**: a transcript is not the deliverable. Follow the three rules in "After the transcription" below before you report back.
- **Quality issues**: if an Estonian or mixed-language transcript looks garbled, re-run with `-l et`. If speaker attribution looks wrong, try `--diarizer pyannote` (if set up) or `--speakers N`.
- **First run on a machine**: `kuula doctor` shows what is missing; `kuula setup` fixes it interactively (model downloads, Full Disk Access for Voice Memos, Finder Quick Action).

## After the transcription

kuula writes to `~/Downloads` or next to the input file. Treat that location as staging, not as the destination. Three rules turn the output into something a reader can use in six months.

### 1. Give the transcript a TL;DR header

Write a short block under the frontmatter, above the first turn. A raw transcript gives a reader no way to judge it: the first minute of a meeting recording is often audio checks and repeated filler. Keep the header under about 100 words, and give it three parts:

- **Coverage** - the duration, and what the recording does *not* contain. Missing minutes matter most, so say when the audio opens mid-sentence.
- **Speaker map** - the inferred mapping, and how much to trust it. Diarizers split turns in the wrong place, so tell the reader to read the text and not the label.
- **Contents** - 3-6 bullets of the topics with timestamp ranges.

```markdown
> [!info] TL;DR - what is in this recording
> **Coverage.** 39 min, covers 11:24-12:04 only. The first ~9 min are missing and the audio opens mid-sentence.
> **Speakers (inferred).** Speaker 1 = the host, Speaker 2 = the interviewer. Some turns are split at the wrong point.
> **Contents.**
> - 00:00-03:00 access-control pushback
> - 03:00-13:35 revenue plan and launch timing
```

### 2. Never edit the turns

The transcript is evidence, and it is addressable by timestamp. Do not correct garbled words, remove fillers, or fix wrong speaker labels. Put every correction in the header block or in the summary. If a transcript and its summary disagree, the summary wins, because it is the file that gets revised.

### 3. Pair it with a summary, and link both ways

When the recording is a meeting or a call, write a separate summary and keep the two files together:

- **Give both files the same stem.** Name the transcript after the summary, plus a ` (transcript)` suffix. kuula names the file from the Voice Memo title, which rarely matches. A shared stem keeps the pair adjacent in search.
- **Put 2-4 topic keywords at the end of the stem**, after a ` - ` separator: `2026-08-13 Weekly sync - rollout, pricing, hiring (transcript).md`. Many note tools match the filename only when you jump between files, so the keywords are what makes a recording findable months later. Take them from the "Contents" bullets of the TL;DR, and include ticket or issue keys. Keywords go last, because file lists truncate from the right and the date must stay visible. Write them once and do not revise them: they describe the recording, not the current state of the work.
- **Link the transcript from the summary, always.** No exceptions. A summary that does not link its evidence is not finished.
- **Link the summary from the transcript header**, so a reader who lands on the raw file finds the interpretation.
- **Keep the two TL;DRs distinct.** The transcript header says what is in the file, and it is frozen. The summary says what came out of the meeting, and it stays current.
