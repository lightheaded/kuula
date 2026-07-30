from __future__ import annotations

import shutil
import sqlite3
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .config import VOICE_MEMOS_DIR

# Core Data timestamps count seconds from 2001-01-01 UTC
CORE_DATA_EPOCH = 978307200


@dataclass
class Memo:
    title: str
    path: Path
    date: datetime | None
    duration: float | None
    evicted: bool

    @property
    def available(self) -> bool:
        return not self.evicted and self.path.exists()


class VoiceMemosUnavailable(RuntimeError):
    pass


def _open_db_copy(db_path: Path) -> sqlite3.Connection:
    """Copy the DB (with WAL sidecars) to a temp dir and open the copy,
    so we never touch Voice Memos' live database."""
    tmp = Path(tempfile.mkdtemp(prefix="kuula-memos-"))
    for suffix in ("", "-wal", "-shm"):
        src = Path(str(db_path) + suffix)
        if src.exists():
            shutil.copy2(src, tmp / src.name)
    return sqlite3.connect(tmp / db_path.name)


def list_memos(limit: int | None = None) -> list[Memo]:
    if not VOICE_MEMOS_DIR.exists():
        raise VoiceMemosUnavailable(
            f"Voice Memos folder not found or not readable: {VOICE_MEMOS_DIR}\n"
            "Grant Full Disk Access to your terminal in System Settings ->\n"
            "Privacy & Security -> Full Disk Access, then restart the terminal."
        )
    db_path = VOICE_MEMOS_DIR / "CloudRecordings.db"
    if not db_path.exists():
        return _list_from_files(limit)
    try:
        return _list_from_db(db_path, limit)
    except sqlite3.Error:
        # Undocumented Apple schema; fall back to plain file listing if it shifts
        return _list_from_files(limit)


def _list_from_db(db_path: Path, limit: int | None) -> list[Memo]:
    conn = _open_db_copy(db_path)
    try:
        rows = conn.execute(
            """
            SELECT COALESCE(NULLIF(ZENCRYPTEDTITLE, ''), NULLIF(ZCUSTOMLABEL, '')),
                   ZPATH, ZDATE, ZDURATION, ZEVICTIONDATE
            FROM ZCLOUDRECORDING
            WHERE ZPATH IS NOT NULL
            ORDER BY ZDATE DESC
            """
        ).fetchall()
    finally:
        tmp_dir = Path(conn.execute("PRAGMA database_list").fetchone()[2]).parent
        conn.close()
        shutil.rmtree(tmp_dir, ignore_errors=True)

    memos = []
    for label, rel_path, zdate, duration, eviction in rows:
        path = VOICE_MEMOS_DIR / Path(rel_path).name
        date = (
            datetime.fromtimestamp(zdate + CORE_DATA_EPOCH, tz=timezone.utc).astimezone()
            if zdate
            else None
        )
        memos.append(
            Memo(
                title=label or path.stem,
                path=path,
                date=date,
                duration=duration,
                evicted=eviction is not None or not path.exists(),
            )
        )
    return memos[:limit] if limit else memos


def _list_from_files(limit: int | None) -> list[Memo]:
    files = sorted(
        VOICE_MEMOS_DIR.glob("*.m4a"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    memos = [
        Memo(
            title=p.stem,
            path=p,
            date=datetime.fromtimestamp(p.stat().st_mtime).astimezone(),
            duration=None,
            evicted=False,
        )
        for p in files
    ]
    return memos[:limit] if limit else memos


def find_memos(query: str | None, latest: bool, limit: int | None = None) -> list[Memo]:
    memos = list_memos()
    if query:
        q = query.lower()
        memos = [m for m in memos if q in m.title.lower()]
    if latest:
        memos = memos[:1]
    return memos[:limit] if limit else memos
