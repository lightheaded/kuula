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
- **Quality issues**: if an Estonian or mixed-language transcript looks garbled, re-run with `-l et`. If speaker attribution looks wrong, try `--diarizer pyannote` (if set up) or `--speakers N`.
- **First run on a machine**: `kuula doctor` shows what is missing; `kuula setup` fixes it interactively (model downloads, Full Disk Access for Voice Memos, Finder Quick Action).
