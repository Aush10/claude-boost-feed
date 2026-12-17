"""SQLite index: schema, merging shards, folder roll-ups and notes."""
from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path

from .config import IS_WINDOWS

COLL = "NOCASE" if IS_WINDOWS else "BINARY"  # Windows paths are case-insensitive

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS entries (
    id      INTEGER PRIMARY KEY,
    path    TEXT NOT NULL COLLATE {COLL},
    parent  TEXT NOT NULL COLLATE {COLL},
    name    TEXT NOT NULL COLLATE {COLL},
    ext     TEXT,
    is_dir  INTEGER NOT NULL,
    size    INTEGER,
    mtime   INTEGER,
    ctime   INTEGER,
    attrs   INTEGER,
    is_link INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS skipped (
    path   TEXT NOT NULL COLLATE {COLL},
    reason TEXT
);
CREATE TABLE IF NOT EXISTS dirs (
    path         TEXT PRIMARY KEY COLLATE {COLL},
    parent       TEXT COLLATE {COLL},
    depth        INTEGER NOT NULL,
    files_direct INTEGER NOT NULL DEFAULT 0,
    files_total  INTEGER NOT NULL DEFAULT 0,
    dirs_total   INTEGER NOT NULL DEFAULT 0,
    size_total   INTEGER NOT NULL DEFAULT 0,
    latest_mtime INTEGER
);
CREATE TABLE IF NOT EXISTS notes (
    id      INTEGER PRIMARY KEY,
    path    TEXT NOT NULL COLLATE {COLL},
    author  TEXT,
    note    TEXT NOT NULL,
    created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE INDEX IF NOT EXISTS notes_path ON notes(path);
"""

INDEXES = """
CREATE INDEX IF NOT EXISTS entries_path   ON entries(path);
CREATE INDEX IF NOT EXISTS entries_parent ON entries(parent);
CREATE INDEX IF NOT EXISTS entries_name   ON entries(name);
CREATE INDEX IF NOT EXISTS entries_ext    ON entries(ext);
CREATE INDEX IF NOT EXISTS entries_mtime  ON entries(mtime);
CREATE INDEX IF NOT EXISTS entries_size   ON entries(size);
CREATE INDEX IF NOT EXISTS dirs_parent    ON dirs(parent);
"""


def connect(path: Path, wal: bool = False) -> sqlite3.Connection:
    """wal=True only for the private build database; the Desktop index stays a single plain file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=30)
    if wal:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
    con.executescript(SCHEMA)
    return con


def _ext(name: str, is_dir: int) -> str | None:
    if is_dir:
        return None
    dot = name.rfind(".")
    return name[dot + 1:].lower() if 0 < dot < len(name) - 1 else None


def merge_shard(con: sqlite3.Connection, shard: Path, batch: int = 20000) -> int:
    """Insert one shard's rows. Caller commits, then deletes the shard."""
    rows, skips, n = [], [], 0
    with open(shard, encoding="utf-8", errors="surrogatepass") as f:
        for line in f:
            r = json.loads(line)
            if r[0] == "f":
                _, path, parent, name, is_dir, size, mtime, ctime, attrs, is_link = r
                rows.append((path, parent, name, _ext(name, is_dir), is_dir, size, mtime, ctime, attrs, is_link))
                n += 1
                if len(rows) >= batch:
                    _insert(con, rows)
                    rows.clear()
            else:
                skips.append((r[1], r[2]))
    _insert(con, rows)
    if skips:
        con.executemany("INSERT INTO skipped(path, reason) VALUES (?, ?)", skips)
    return n


def _insert(con: sqlite3.Connection, rows: list) -> None:
    if rows:
        con.executemany(
            "INSERT INTO entries(path, parent, name, ext, is_dir, size, mtime, ctime, attrs, is_link)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)", rows)


def _key(p: str) -> str:
    return p.lower() if IS_WINDOWS else p


def build_rollups(con: sqlite3.Connection, root: str) -> None:
    """Folder summaries: file counts, sizes and latest change, totalled up the tree."""
    con.execute("DELETE FROM dirs")
    dirs: dict[str, list] = {}  # key -> [path, parent, files_direct, files_total, dirs_total, size_total, latest]
    dirs[_key(root)] = [root, None, 0, 0, 0, 0, None]
    for path, parent, mtime in con.execute("SELECT path, parent, mtime FROM entries WHERE is_dir=1 AND is_link=0"):
        dirs[_key(path)] = [path, parent, 0, 0, 0, 0, mtime]
    for parent, cnt, size, latest in con.execute(
            "SELECT parent, COUNT(*), COALESCE(SUM(size),0), MAX(mtime) FROM entries WHERE is_dir=0 AND is_link=0 GROUP BY parent"):
        d = dirs.get(_key(parent))
        if d is None:
            continue
        d[2] = d[3] = cnt
        d[5] = size
        d[6] = latest if d[6] is None else max(d[6], latest or 0)

    def depth(p: str) -> int:
        rel = os.path.relpath(p, root) if p != root else "."
        return 0 if rel == "." else rel.count(os.sep) + 1

    order = sorted(dirs.values(), key=lambda d: depth(d[0]), reverse=True)
    for d in order:  # deepest first, so children are final before their parent adds them
        if d[1] is None:
            continue
        p = dirs.get(_key(d[1]))
        if p is None:
            continue
        p[3] += d[3]
        p[4] += d[4] + 1
        p[5] += d[5]
        if d[6] is not None:
            p[6] = d[6] if p[6] is None else max(p[6], d[6])
    con.executemany(
        "INSERT OR REPLACE INTO dirs(path, parent, depth, files_direct, files_total, dirs_total, size_total, latest_mtime)"
        " VALUES (?,?,?,?,?,?,?,?)",
        [(d[0], d[1], depth(d[0]), d[2], d[3], d[4], d[5], d[6]) for d in order])


def finalize(con: sqlite3.Connection, root: str, started: int, units: int) -> None:
    build_rollups(con, root)
    con.executescript(INDEXES)
    files, dirs_, size = con.execute(
        "SELECT SUM(is_dir=0 AND is_link=0), SUM(is_dir=1 AND is_link=0),"
        " COALESCE(SUM(CASE WHEN is_link=0 THEN size END),0) FROM entries").fetchone()
    skipped = con.execute("SELECT COUNT(*) FROM skipped").fetchone()[0]
    meta = {
        "root": root, "scan_started": started, "scan_finished": int(time.time()),
        "files": files or 0, "folders": dirs_ or 0, "bytes": size, "skipped": skipped,
        "units": units, "schema": 1,
    }
    con.executemany("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
                    [(k, json.dumps(v)) for k, v in meta.items()])
    con.commit()


def carry_notes(con: sqlite3.Connection, old_index: Path) -> int:
    """Copy notes from the previous index so rescans never lose them."""
    if not old_index.exists():
        return 0
    try:
        old = sqlite3.connect(f"file:{old_index}?mode=ro", uri=True, timeout=30)
        rows = old.execute("SELECT path, author, note, created FROM notes").fetchall()
        old.close()
    except sqlite3.Error:
        return 0
    con.execute("DELETE FROM notes")
    con.executemany("INSERT INTO notes(path, author, note, created) VALUES (?,?,?,?)", rows)
    con.commit()
    return len(rows)
