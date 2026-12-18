"""Small, bounded questions against the index, so nobody (human or AI) has to read it all."""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from pathlib import Path

from . import db

_DUR = re.compile(r"^(\d+(?:\.\d+)?)\s*(h|d|w|mo|y)$", re.I)
_UNIT = {"h": 3600, "d": 86400, "w": 7 * 86400, "mo": 30 * 86400, "y": 365 * 86400}


def parse_duration(text: str) -> int:
    m = _DUR.match(text.strip())
    if not m:
        raise ValueError(f"bad duration {text!r}; use e.g. 12h, 7d, 2w, 6mo, 1y")
    return int(float(m.group(1)) * _UNIT[m.group(2).lower()])


def human_size(n: int | None) -> str:
    if n is None:
        return "?"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


def human_time(t: int | None) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(t)) if t else "?"


def open_index(path: Path, readonly: bool = True) -> sqlite3.Connection:
    if readonly:
        if not path.exists():
            raise FileNotFoundError(f"No index at {path}. Run `nip scan` first.")
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30)
    else:
        con = db.connect(path)
    con.row_factory = sqlite3.Row
    return con


def _like_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _glob_to_like(pattern: str) -> str:
    return _like_escape(pattern).replace("*", "%").replace("?", "_")


def _under(path: str | None) -> tuple[str, list]:
    """SQL fragment limiting results to a folder subtree."""
    if not path:
        return "", []
    base = os.path.normpath(path).rstrip("\\/")
    return " AND (path = ? OR path LIKE ? ESCAPE '\\')", [base, _like_escape(base + os.sep) + "%"]


def find(con, pattern: str, under: str | None = None, kind: str = "any", limit: int = 50) -> list[dict]:
    """Glob (*.pdf, invoice*) or plain text (matched anywhere in the name)."""
    like = _glob_to_like(pattern) if any(c in pattern for c in "*?") else "%" + _like_escape(pattern) + "%"
    sql = "SELECT path, is_dir, size, mtime FROM entries WHERE name LIKE ? ESCAPE '\\'"
    args: list = [like]
    if kind == "file":
        sql += " AND is_dir=0"
    elif kind == "dir":
        sql += " AND is_dir=1"
    frag, a = _under(under)
    sql += frag + " ORDER BY length(path), path LIMIT ?"
    return [dict(r) for r in con.execute(sql, args + a + [limit])]


def ls(con, path: str, limit: int = 50) -> dict:
    base = os.path.normpath(path)
    if base.endswith(":"):
        base += os.sep
    folder = con.execute("SELECT * FROM dirs WHERE path = ?", (base,)).fetchone()
    if folder is None:
        raise LookupError(f"{base} is not an indexed folder")
    subdirs = [dict(r) for r in con.execute(
        "SELECT path, files_total, dirs_total, size_total, latest_mtime FROM dirs WHERE parent = ?"
        " ORDER BY size_total DESC LIMIT ?", (base, limit))]
    links = [dict(r) for r in con.execute(
        "SELECT path FROM entries WHERE parent = ? AND is_link=1 ORDER BY name LIMIT ?", (base, limit))]
    files = [dict(r) for r in con.execute(
        "SELECT path, size, mtime FROM entries WHERE parent = ? AND is_dir=0 ORDER BY name LIMIT ?", (base, limit))]
    return {"folder": dict(folder), "subfolders": subdirs, "links": links, "files": files,
            "notes": notes(con, base, exact=True)}


def recent(con, since: str = "7d", under: str | None = None, limit: int = 50) -> list[dict]:
    cutoff = int(time.time()) - parse_duration(since)
    frag, a = _under(under)
    return [dict(r) for r in con.execute(
        "SELECT path, size, mtime FROM entries WHERE is_dir=0 AND mtime >= ?" + frag +
        " ORDER BY mtime DESC LIMIT ?", [cutoff] + a + [limit])]


def big(con, top: int = 20, under: str | None = None, folders: bool = False, all_levels: bool = False) -> list[dict]:
    frag, a = _under(under)
    if folders:
        own = " AND path != ?" if under else ""
        # Hide pass-through folders (one subfolder holds 90%+ of the size), so a chain like
        # Steam -> steamapps -> common is shown once, at the level where the space actually splits.
        chain = "" if all_levels else (
            " AND NOT EXISTS (SELECT 1 FROM dirs c WHERE c.parent = dirs.path"
            " AND c.size_total >= 0.9 * dirs.size_total)")
        return [dict(r) for r in con.execute(
            "SELECT path, size_total AS size, files_total, latest_mtime AS mtime FROM dirs WHERE depth > 0" + frag +
            own + chain + " ORDER BY size_total DESC, depth LIMIT ?", a + a[:1] + [top])]
    return [dict(r) for r in con.execute(
        "SELECT path, size, mtime FROM entries WHERE is_dir=0" + frag + " ORDER BY size DESC LIMIT ?", a + [top])]


def stale(con, older: str = "1y", under: str | None = None, limit: int = 30) -> list[dict]:
    """Top-most folders with nothing changed since the cutoff, biggest first."""
    cutoff = int(time.time()) - parse_duration(older)
    frag, a = _under(under)
    frag = frag.replace("path", "d.path")
    return [dict(r) for r in con.execute(
        "SELECT d.path, d.size_total AS size, d.files_total, d.latest_mtime AS mtime FROM dirs d"
        " LEFT JOIN dirs p ON p.path = d.parent"
        " WHERE d.files_total > 0 AND d.latest_mtime < ? AND (p.path IS NULL OR p.latest_mtime >= ?)" + frag +
        " ORDER BY d.size_total DESC LIMIT ?", [cutoff, cutoff] + a + [limit])]


def add_note(con, path: str, note: str, author: str | None = None) -> None:
    con.execute("INSERT INTO notes(path, author, note, created) VALUES (?,?,?,?)",
                (os.path.normpath(path), author, note, int(time.time())))
    con.commit()


def notes(con, under: str | None = None, exact: bool = False, limit: int = 100) -> list[dict]:
    if under and exact:
        sql, a = " AND path = ?", [os.path.normpath(under)]
    else:
        sql, a = _under(under)
    return [dict(r) for r in con.execute(
        "SELECT path, author, note, created FROM notes WHERE 1=1" + sql + " ORDER BY created DESC LIMIT ?",
        a + [limit])]


def info(con) -> dict:
    out = {r["key"]: json.loads(r["value"]) for r in con.execute("SELECT key, value FROM meta")}
    out["notes"] = con.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    out["tables"] = {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for (t,) in
                     con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()}
    return out
