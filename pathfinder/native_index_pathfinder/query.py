"""Small, bounded questions against the index, so nobody (human or AI) has to read it all."""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from pathlib import Path

from . import db

SEP = os.sep
_DUR = re.compile(r"^(\d+(?:\.\d+)?)\s*(h|d|w|mo|y)$", re.I)
_UNIT = {"h": 3600, "d": 86400, "w": 7 * 86400, "mo": 30 * 86400, "y": 365 * 86400}

# Full path of a file row f in folder row d (the root folder's path already ends with a separator).
FILE_PATH = (f"(CASE WHEN substr(d.path, -1) = '{SEP}' THEN d.path || f.name "
             f"ELSE d.path || '{SEP}' || f.name END)")
NOT_LINK = "f.flags & 1 = 0"


class OldIndexError(LookupError):
    pass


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


def open_index(path: Path, readonly: bool = True, check_schema: bool = True) -> sqlite3.Connection:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No index at {path}. Run `nip scan` first.")
    if readonly:
        con = sqlite3.connect(db.ro_uri(path), uri=True, timeout=30)
    else:
        con = db.connect(path)
    con.row_factory = sqlite3.Row
    if check_schema and db.schema_of(con) != db.SCHEMA_VERSION:
        con.close()
        raise OldIndexError(f"The index at {path} is from an older nip. Run `nip scan` to rebuild it "
                            "(notes are kept).")
    return con


def _like_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _norm(path: str) -> str:
    """Normalise a user-given path. '~' means the home folder, as the map writes it."""
    base = os.path.normpath(os.path.expanduser(path))
    if base.endswith(":"):
        base += SEP
    return base


def subtree_range(p: str) -> tuple[str, str]:
    """[lo, hi) bounds matching every path strictly inside folder p, using the path index."""
    prefix = p if p.endswith(SEP) else p + SEP
    return prefix, prefix[:-1] + chr(ord(SEP) + 1)


def _within(col: str, under: str | None) -> tuple[str, list]:
    """SQL limiting a folder-path column to a folder and everything below it."""
    if not under:
        return "", []
    base = _norm(under)
    lo, hi = subtree_range(base)
    return f" AND ({col} = ? OR ({col} >= ? AND {col} < ?))", [base, lo, hi]


def find(con, pattern: str, under: str | None = None, kind: str = "any", limit: int = 50) -> list[dict]:
    """Glob (*.pdf, invoice*) or plain text (matched anywhere in the name)."""
    like = (_like_escape(pattern).replace("*", "%").replace("?", "_") if any(c in pattern for c in "*?")
            else "%" + _like_escape(pattern) + "%")
    parts, args = [], []
    if kind in ("any", "file"):
        w, a = _within("d.path", under)
        parts.append(f"SELECT {FILE_PATH} AS path, 0 AS is_dir, f.size AS size, f.mtime AS mtime"
                     f" FROM files f JOIN dirs d ON d.id = f.dir_id WHERE f.name LIKE ? ESCAPE '\\'{w}")
        args += [like] + a
    if kind in ("any", "dir"):
        w, a = _within("d.path", under)
        parts.append("SELECT d.path AS path, 1 AS is_dir, d.size_total AS size, d.latest_mtime AS mtime"
                     f" FROM dirs d WHERE d.parent_id IS NOT NULL AND d.name LIKE ? ESCAPE '\\'{w}")
        args += [like] + a
    sql = "SELECT * FROM (" + " UNION ALL ".join(parts) + ") ORDER BY length(path), path LIMIT ?"
    return [dict(r) for r in con.execute(sql, args + [limit])]


def folder(con, path: str):
    return con.execute("SELECT * FROM dirs WHERE path = ?", (_norm(path),)).fetchone()


def ls(con, path: str, limit: int = 50) -> dict:
    d = folder(con, path)
    if d is None:
        raise LookupError(f"{_norm(path)} is not an indexed folder")
    subdirs = [dict(r) for r in con.execute(
        "SELECT path, files_total, dirs_total, size_total, latest_mtime FROM dirs WHERE parent_id = ?"
        " ORDER BY size_total DESC LIMIT ?", (d["id"], limit))]
    links = [dict(r) for r in con.execute(
        f"SELECT {FILE_PATH} AS path FROM files f JOIN dirs d ON d.id = f.dir_id"
        " WHERE f.dir_id = ? AND f.flags & 1 ORDER BY f.name LIMIT ?", (d["id"], limit))]
    files = [dict(r) for r in con.execute(
        f"SELECT {FILE_PATH} AS path, f.size, f.mtime FROM files f JOIN dirs d ON d.id = f.dir_id"
        f" WHERE f.dir_id = ? AND {NOT_LINK} ORDER BY f.name LIMIT ?", (d["id"], limit))]
    return {"folder": {k: d[k] for k in d.keys()}, "subfolders": subdirs, "links": links, "files": files,
            "notes": notes(con, d["path"], exact=True)}


def recent(con, since: str = "7d", under: str | None = None, limit: int = 50) -> list[dict]:
    cutoff = int(time.time()) - parse_duration(since)
    w, a = _within("d.path", under)
    return [dict(r) for r in con.execute(
        f"SELECT {FILE_PATH} AS path, f.size, f.mtime FROM files f JOIN dirs d ON d.id = f.dir_id"
        f" WHERE {NOT_LINK} AND f.mtime >= ?{w} ORDER BY f.mtime DESC LIMIT ?", [cutoff] + a + [limit])]


def big(con, top: int = 20, under: str | None = None, folders: bool = False, all_levels: bool = False) -> list[dict]:
    if folders:
        w, a = _within("d.path", under)
        own = " AND d.path != ?" if under else ""
        # Hide pass-through folders (one subfolder holds 90%+ of the size), so a chain like
        # Steam -> steamapps -> common is shown once, at the level where the space actually splits.
        chain = "" if all_levels else (
            " AND NOT EXISTS (SELECT 1 FROM dirs c WHERE c.parent_id = d.id AND c.size_total >= 0.9 * d.size_total)")
        return [dict(r) for r in con.execute(
            "SELECT d.path, d.size_total AS size, d.files_total, d.latest_mtime AS mtime FROM dirs d"
            f" WHERE d.depth > 0{w}{own}{chain} ORDER BY d.size_total DESC, d.depth LIMIT ?",
            a + a[:1] + [top])]
    w, a = _within("d.path", under)
    return [dict(r) for r in con.execute(
        f"SELECT {FILE_PATH} AS path, f.size, f.mtime FROM files f JOIN dirs d ON d.id = f.dir_id"
        f" WHERE {NOT_LINK}{w} ORDER BY f.size DESC LIMIT ?", a + [top])]


def stale(con, older: str = "1y", under: str | None = None, limit: int = 30) -> list[dict]:
    """Top-most folders with nothing changed since the cutoff, biggest first."""
    cutoff = int(time.time()) - parse_duration(older)
    w, a = _within("d.path", under)
    return [dict(r) for r in con.execute(
        "SELECT d.path, d.size_total AS size, d.files_total, d.latest_mtime AS mtime FROM dirs d"
        " LEFT JOIN dirs p ON p.id = d.parent_id"
        " WHERE d.files_total > 0 AND d.latest_mtime < ? AND (p.id IS NULL OR p.latest_mtime >= ?)" + w +
        " ORDER BY d.size_total DESC LIMIT ?", [cutoff, cutoff] + a + [limit])]


def add_note(con, path: str, note: str, author: str | None = None) -> None:
    con.execute("INSERT INTO notes(path, author, note, created) VALUES (?,?,?,?)",
                (_norm(path), author, note, int(time.time())))
    con.commit()


def notes(con, under: str | None = None, exact: bool = False, limit: int = 100) -> list[dict]:
    if under and exact:
        sql, a = " AND path = ?", [_norm(under)]
    else:
        sql, a = _within("path", under)
    return [dict(r) for r in con.execute(
        "SELECT path, author, note, created FROM notes WHERE 1=1" + sql + " ORDER BY created DESC LIMIT ?",
        a + [limit])]


def info(con) -> dict:
    out = {r["key"]: json.loads(r["value"]) for r in con.execute("SELECT key, value FROM meta")}
    out["notes"] = con.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    out["tables"] = {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for (t,) in
                     con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()}
    return out
