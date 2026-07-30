from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

AUDIO_EXTENSIONS = {
    ".m4a", ".mp3", ".wav", ".flac", ".ogg", ".opus", ".aac", ".wma",
    ".aiff", ".aif", ".caf", ".amr", ".mp4", ".mov", ".m4v", ".webm", ".mkv",
}


class FfmpegMissingError(RuntimeError):
    pass


def require_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise FfmpegMissingError(
            "ffmpeg is required but not found. Install it with: brew install ffmpeg"
        )


def probe_duration(path: Path) -> float | None:
    require_ffmpeg()
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", str(path),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    try:
        return float(json.loads(result.stdout)["format"]["duration"])
    except (KeyError, ValueError, json.JSONDecodeError):
        return None


def to_wav(path: Path, sample_rate: int = 16000) -> Path:
    """Convert any audio/video file to mono 16 kHz wav in a temp dir."""
    require_ffmpeg()
    tmp_dir = Path(tempfile.mkdtemp(prefix="kuula-"))
    wav_path = tmp_dir / (path.stem + ".wav")
    result = subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(path),
            "-ac", "1", "-ar", str(sample_rate),
            "-vn", str(wav_path),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed to convert {path.name}: {result.stderr.strip()}")
    return wav_path
