from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel

from .config import (
    PARAKEET_MODEL,
    VOICE_MEMOS_DIR,
    WHISPER_ET_SOURCE,
    WHISPER_MULTILINGUAL_MODEL,
)
from .convert import converted_path, ensure_converted

console = Console()

FDA_PANE = "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"


def _say(msg: str) -> None:
    console.print(msg)


def _step(title: str) -> None:
    console.print()
    console.print(Panel.fit(title, style="bold cyan"))


def run_setup() -> None:
    console.print(Panel.fit("kuula setup", style="bold"))
    _say(
        "This wizard checks dependencies, downloads the speech models, and "
        "installs the macOS integrations. Everything runs locally; nothing "
        "leaves your machine. You can re-run it any time."
    )

    _check_ffmpeg()
    _download_models()
    _check_voice_memos()
    _install_quick_action()
    _explain_shortcut()
    _offer_pyannote()

    _step("All set")
    _say("Try it:")
    _say("  [bold]kuula memos[/bold]            list your Voice Memos recordings")
    _say("  [bold]kuula memos --latest[/bold]   transcribe the newest one")
    _say("  [bold]kuula some-file.m4a[/bold]    transcribe any audio file")
    _say("Run [bold]kuula doctor[/bold] any time to re-check this machine.")


def _check_ffmpeg() -> None:
    _step("1/6 ffmpeg")
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        _say("[green]ffmpeg is installed.[/green]")
        return
    if shutil.which("brew") and typer.confirm(
        "ffmpeg is missing. Install it now with Homebrew?", default=True
    ):
        subprocess.run(["brew", "install", "ffmpeg"], check=False)
        if shutil.which("ffmpeg"):
            _say("[green]ffmpeg installed.[/green]")
            return
    _say("[red]ffmpeg is required.[/red] Install it with: brew install ffmpeg")


def _download_models() -> None:
    _step("2/6 Speech models (downloaded once, cached locally)")

    _say(f"Main model: [bold]{WHISPER_MULTILINGUAL_MODEL}[/bold] (~1.6 GB)")
    if typer.confirm("Download it now?", default=True):
        from huggingface_hub import snapshot_download

        snapshot_download(WHISPER_MULTILINGUAL_MODEL)
        _say("[green]Whisper model ready.[/green]")

    _say(
        f"\nEstonian model: [bold]{WHISPER_ET_SOURCE}[/bold] (~1.7 GB). "
        "Used automatically when Estonian speech is detected."
    )
    if typer.confirm("Download and convert it now?", default=True):
        ensure_converted(WHISPER_ET_SOURCE, progress=lambda m: _say(f"[dim]{m}[/dim]"))
        _say(f"[green]Estonian model ready[/green] at {converted_path(WHISPER_ET_SOURCE)}")

    _say(
        f"\nOptional fast engine: [bold]{PARAKEET_MODEL}[/bold] (~1.2 GB). "
        "Fully verbatim output, used only with --engine parakeet."
    )
    if typer.confirm("Download it too?", default=False):
        from parakeet_mlx import from_pretrained

        from_pretrained(PARAKEET_MODEL)
        _say("[green]Parakeet model ready.[/green]")

    _say("\nSpeaker-diarization models (senko, a few hundred MB).")
    if typer.confirm("Warm them up now?", default=True):
        from .diarize.senko_diarizer import import_senko

        import_senko().Diarizer(quiet=True, warmup=False)
        _say("[green]Diarization models ready.[/green]")


def _check_voice_memos() -> None:
    _step("3/6 Voice Memos access")
    if VOICE_MEMOS_DIR.exists() and os.access(VOICE_MEMOS_DIR, os.R_OK):
        _say("[green]Voice Memos recordings are readable.[/green]")
        return
    _say(
        "kuula cannot read the Voice Memos folder yet. `kuula memos` needs your\n"
        "terminal app to have [bold]Full Disk Access[/bold]:\n"
        "  1. System Settings -> Privacy & Security -> Full Disk Access\n"
        "  2. Enable your terminal app (Terminal, iTerm2, ...)\n"
        "  3. Restart the terminal and re-run kuula setup\n"
        "Transcribing ordinary files works without this."
    )
    if typer.confirm("Open that settings pane now?", default=True):
        subprocess.run(["open", FDA_PANE], check=False)


def _install_quick_action() -> None:
    _step("4/6 Finder Quick Action (right-click -> Transcribe with kuula)")
    from .quick_action import install_quick_action, quick_action_installed

    if quick_action_installed():
        _say("[green]Quick Action already installed.[/green]")
        return
    if typer.confirm("Install the Quick Action?", default=True):
        dest = install_quick_action()
        _say(
            f"[green]Installed[/green] {dest.name} -> right-click any audio file in "
            "Finder -> Quick Actions -> Transcribe with kuula.\n"
            "The transcript lands next to the file; you get a notification when done."
        )


def _explain_shortcut() -> None:
    _step("5/6 Voice Memos share-sheet Shortcut (optional)")
    _say(
        "To transcribe straight from the Voice Memos app, create a two-action\n"
        "Shortcut (Apple requires Shortcuts to be created in the app):\n"
        "  1. Shortcuts app -> + -> name it [bold]Transcribe with kuula[/bold]\n"
        "  2. Add action [bold]Run Shell Script[/bold], shell zsh, pass input: as arguments,\n"
        "     script:\n"
        '     export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"\n'
        '     kuula transcribe "$@" -o "$HOME/Downloads"\n'
        "  3. In the shortcut's details (i), tick [bold]Use as Quick Action[/bold] and\n"
        "     [bold]Services Menu[/bold], and set 'Receive' to [bold]Media/Files[/bold].\n"
        "Then: select a recording in Voice Memos -> share/Services -> the Shortcut."
    )
    if typer.confirm("Open the Shortcuts app now?", default=False):
        subprocess.run(["open", "-a", "Shortcuts"], check=False)


def _offer_pyannote() -> None:
    _step("6/6 Higher-accuracy diarization (optional)")
    installed = importlib.util.find_spec("pyannote") is not None
    token = bool(os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN"))
    if installed and token:
        _say("[green]pyannote is installed and HF_TOKEN is set.[/green] Use --diarizer pyannote.")
        return
    _say(
        "The default diarizer (senko) needs no accounts and works offline.\n"
        "For the highest speaker-labelling accuracy you can add pyannote's\n"
        "community-1 model. It is free but gated on Hugging Face:\n"
        f"  1. Reinstall with the extra:  uv tool install --python {sys.version_info.major}.{sys.version_info.minor} 'kuula[pyannote]'\n"
        "  2. Accept the terms at https://huggingface.co/pyannote/speaker-diarization-community-1\n"
        "  3. Create a read token at https://huggingface.co/settings/tokens\n"
        "  4. export HF_TOKEN=...  (add it to your shell profile)\n"
        "Then transcribe with:  kuula file.m4a --diarizer pyannote"
    )
