from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .config import MEMO_OUTPUT_DIR
from .output import FORMATS, render

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="Local, diarized speech-to-text for Apple Silicon Macs. "
    "First-class Estonian and English support.",
)
console = Console(stderr=True)


def _progress(msg: str) -> None:
    console.print(f"[dim]{msg}[/dim]")


_ILLEGAL = re.compile(r'\s*[/\\:*?"<>|\x00-\x1f]+\s*')
_RESERVED = re.compile(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)", re.IGNORECASE)
_STEM_LIMIT = 120


def _safe_filename(name: str) -> str:
    """Build a stem that is safe on macOS, Windows, Android and Linux.

    Beyond stripping the characters Windows rejects, this normalises to NFC.
    macOS happily writes decomposed (NFD) names, which file syncs treat as
    different bytes from the NFC form every other OS produces - the usual
    cause of a note that syncs everywhere except one device.
    """
    name = unicodedata.normalize("NFC", name)
    name = _ILLEGAL.sub(" - ", name)
    # Trailing dots and spaces are silently dropped by Windows; reserved
    # device names cannot be used at all, with or without an extension.
    name = name[:_STEM_LIMIT].strip(" .-")
    if _RESERVED.match(name):
        name = f"{name}_"
    return name or "transcript"


def _write(transcript, out: Path, fmt: str, frontmatter: bool) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(transcript, fmt, frontmatter), encoding="utf-8")
    return out


LangOpt = typer.Option(
    "auto", "--lang", "-l", help="Language: auto, et, en, or any ISO 639-1 code."
)
EngineOpt = typer.Option(
    "auto", "--engine", help="ASR engine: auto, parakeet, whisper."
)
ModelOpt = typer.Option(
    None, "--model", help="Hugging Face model repo override (requires --engine)."
)
DiarizerOpt = typer.Option(
    "senko", "--diarizer", "-d", help="Speaker diarizer: senko, pyannote, none."
)
SpeakersOpt = typer.Option(
    None, "--speakers", "-s", help="Number of speakers, if known (pyannote only)."
)
FormatOpt = typer.Option(
    "md", "--format", "-f", help=f"Output format: {', '.join(FORMATS)}."
)
OutputOpt = typer.Option(
    None, "--output", "-o", help="Output file or directory (default: next to the input)."
)
FrontmatterOpt = typer.Option(
    True, "--frontmatter/--no-frontmatter", help="Include YAML frontmatter in md output."
)
StdoutOpt = typer.Option(
    False, "--stdout", help="Print the transcript to stdout instead of writing a file."
)


def _run_transcription(
    path: Path,
    default_dir: Path | None,
    lang: str,
    engine: str,
    model: str | None,
    diarizer: str,
    speakers: int | None,
    fmt: str,
    output: Path | None,
    frontmatter: bool,
    to_stdout: bool,
    title: str | None = None,
) -> None:
    from .pipeline import transcribe_file

    console.print(f"[bold]{title or path.name}[/bold]")
    transcript = transcribe_file(
        path,
        lang=lang,
        engine=engine,
        model=model,
        diarizer=diarizer,
        num_speakers=speakers,
        progress=_progress,
    )
    if to_stdout:
        print(render(transcript, fmt, frontmatter))
        return

    stem = _safe_filename(title or path.stem)
    if output is not None and (output.is_dir() or output.suffix == ""):
        out = output / f"{stem}.{fmt}"
    elif output is not None:
        out = output
    else:
        out = (default_dir or path.parent) / f"{stem}.{fmt}"
    _write(transcript, out, fmt, frontmatter)
    speakers_found = len({t.speaker for t in transcript.turns})
    console.print(
        f"[green]Wrote[/green] {out} "
        f"[dim]({len(transcript.turns)} turns, {speakers_found} speaker(s))[/dim]"
    )


@app.command()
def transcribe(
    files: list[Path] = typer.Argument(..., help="Audio or video files to transcribe."),
    lang: str = LangOpt,
    engine: str = EngineOpt,
    model: Optional[str] = ModelOpt,
    diarizer: str = DiarizerOpt,
    speakers: Optional[int] = SpeakersOpt,
    fmt: str = FormatOpt,
    output: Optional[Path] = OutputOpt,
    frontmatter: bool = FrontmatterOpt,
    stdout: bool = StdoutOpt,
) -> None:
    """Transcribe one or more audio/video files with speaker diarization."""
    for path in files:
        if not path.exists():
            console.print(f"[red]Not found:[/red] {path}")
            raise typer.Exit(1)
    for path in files:
        _run_transcription(
            path, None, lang, engine, model, diarizer, speakers,
            fmt, output, frontmatter, stdout,
        )


@app.command()
def memos(
    query: Optional[str] = typer.Argument(
        None, help="Match against recording titles (case-insensitive substring)."
    ),
    latest: bool = typer.Option(False, "--latest", help="Transcribe the newest match."),
    list_only: bool = typer.Option(False, "--list", help="List matches without transcribing."),
    all_matches: bool = typer.Option(False, "--all", help="Transcribe every match."),
    limit: int = typer.Option(20, "--limit", help="Max recordings to list."),
    lang: str = LangOpt,
    engine: str = EngineOpt,
    model: Optional[str] = ModelOpt,
    diarizer: str = DiarizerOpt,
    speakers: Optional[int] = SpeakersOpt,
    fmt: str = FormatOpt,
    output: Optional[Path] = OutputOpt,
    frontmatter: bool = FrontmatterOpt,
    stdout: bool = StdoutOpt,
) -> None:
    """Browse and transcribe Apple Voice Memos recordings.

    With no arguments, lists recent recordings. Transcripts go to ~/Downloads
    unless -o is given.
    """
    from .memos import VoiceMemosUnavailable, find_memos

    try:
        matches = find_memos(query, latest)
    except VoiceMemosUnavailable as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1)

    if not matches:
        console.print("No matching recordings." if query else "No recordings found.")
        raise typer.Exit(1)

    should_list = list_only or (not latest and not query) or (len(matches) > 1 and not all_matches)
    if should_list:
        table = Table(title="Voice Memos recordings")
        table.add_column("Date")
        table.add_column("Title")
        table.add_column("Duration", justify="right")
        table.add_column("")
        for m in matches[:limit]:
            date = m.date.strftime("%Y-%m-%d %H:%M") if m.date else "?"
            mins = f"{int(m.duration // 60)}:{int(m.duration % 60):02d}" if m.duration else "?"
            table.add_row(date, m.title, mins, "" if m.available else "[yellow]in iCloud[/yellow]")
        console.print(table)
        if len(matches) > 1 and query and not list_only:
            console.print(
                "[dim]Multiple matches. Narrow the query, or use --latest / --all.[/dim]"
            )
        if not query and not list_only:
            console.print('[dim]Transcribe with: kuula memos "title" or kuula memos --latest[/dim]')
        return

    for memo in matches:
        if not memo.available:
            console.print(
                f"[yellow]'{memo.title}' is offloaded to iCloud.[/yellow] Open Voice Memos, "
                "tap the recording once to download it, then retry."
            )
            continue
        date_prefix = memo.date.strftime("%Y-%m-%d") if memo.date else ""
        title = memo.title
        if date_prefix and not title.startswith(date_prefix):
            title = f"{date_prefix} {title}"
        _run_transcription(
            memo.path, MEMO_OUTPUT_DIR, lang, engine, model, diarizer, speakers,
            fmt, output, frontmatter, stdout, title=title,
        )


@app.command()
def doctor() -> None:
    """Check that everything kuula needs is in place."""
    from .doctor import run_checks

    checks = run_checks()
    table = Table(title=f"kuula {__version__} doctor")
    table.add_column("")
    table.add_column("Check")
    table.add_column("Detail")
    problems = []
    for c in checks:
        mark = "[green]ok[/green]" if c.ok else ("[red]fail[/red]" if c.required else "[yellow]--[/yellow]")
        table.add_row(mark, c.name, c.detail)
        if not c.ok and c.hint:
            problems.append((c.name, c.hint, c.required))
    console.print(table)
    for name, hint, required in problems:
        style = "red" if required else "yellow"
        console.print(f"[{style}]{name}[/{style}]: {hint}")
    if any(not c.ok and c.required for c in checks):
        raise typer.Exit(1)


@app.command()
def setup() -> None:
    """Interactive first-run setup: models, permissions, integrations."""
    from .setup_wizard import run_setup

    run_setup()


def _version_callback(value: bool) -> None:
    if value:
        print(f"kuula {__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    version: bool = typer.Option(
        False, "--version", "-V", callback=_version_callback, is_eager=True
    ),
) -> None:
    pass


def main() -> None:
    # UX shortcut: `kuula file.m4a` works without the transcribe subcommand
    if len(sys.argv) > 1 and sys.argv[1] not in {
        "transcribe", "memos", "doctor", "setup", "--help", "-h", "--version", "-V",
    }:
        if Path(sys.argv[1]).expanduser().exists():
            sys.argv.insert(1, "transcribe")
    app()
