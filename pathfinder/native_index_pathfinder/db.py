"""SQLite index, schema 2: folders stored once, files point at their folder.

Schema 1 (0.1-0.2) stored the full path, parent and name for every row plus six indexes (about 700 bytes a
row on a real C: drive). Schema 2 stores each folder's path once and only a name, size, time and flags per file.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import time
from pathlib import Path

from .config import IS_WINDOWS

SCHEMA_VERSION = 2
COLL = "NOCASE" if IS_WINDOWS else "BINARY"  # Windows paths are case-insensitive
SEP = os.sep

# flags
LINK, HIDDEN, SYSTEM, READONLY = 1, 2, 4, 8
_WIN_READONLY, _WIN_HIDDEN, _WIN_SYSTEM = 0x1, 0x2, 0x4

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS dirs (
    id           INTEGER PRIMARY KEY,
    parent_id    INTEGER,
    name         TEXT NOT NULL COLLATE {COLL},
    path         TEXT NOT NULL UNIQUE COLLATE {COLL},
    depth        INTEGER NOT NULL DEFAULT 0,
    files_direct INTEGER NOT NULL DEFAULT 0,
    files_total  INTEGER NOT NULL DEFAULT 0,
    dirs_total   INTEGER NOT NULL DEFAULT 0,
    size_total   INTEGER NOT NULL DEFAULT 0,
    latest_mtime INTEGER,
    mtime        INTEGER,
    flags        INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS files (
    dir_id INTEGER NOT NULL,
    name   TEXT NOT NULL COLLATE {COLL},
    size   INTEGER,
    mtime  INTEGER,
    flags  INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS skipped (
    path   TEXT NOT NULL COLLATE {COLL},
    reason TEXT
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
CREATE INDEX IF NOT EXISTS skipped_path ON skipped(path);
"""

INDEXES = """
CREATE INDEX IF NOT EXISTS dirs_parent ON dirs(parent_id);
CREATE INDEX IF NOT EXISTS files_dir   ON files(dir_id);
"""


def connect(path: Path, wal: bool = False) -> sqlite3.Connection:
    """wal=True only for the private build database; the index itself stays a single plain file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=30)
    if wal:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
    con.executescript(SCHEMA)
    return con


def ro_uri(path: Path) -> str:
    """Read-only SQLite URI that survives '#', '?' and spaces in the path."""
    return Path(path).resolve().as_uri() + "?mode=ro"


def schema_of(con: sqlite3.Connection) -> int | None:
    try:
        row = con.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
    except sqlite3.Error:
        return None
    return json.loads(row[0]) if row else None


def _key(p: str) -> str:
    return p.lower() if IS_WINDOWS else p


def clean(s: str) -> tuple[str, bool]:
    """Replace unpaired surrogates (possible in Windows names) so SQLite can store the text."""
    try:
        s.encode("utf-8")
        return s, False
    except UnicodeEncodeError:
        return "".join("\ufffd" if 0xD800 <= ord(c) <= 0xDFFF else c for c in s), True


def _flags(name: str, attrs, is_link) -> int:
    f = LINK if is_link else 0
    if attrs is not None and IS_WINDOWS:
        if attrs & _WIN_HIDDEN:
            f |= HIDDEN
        if attrs & _WIN_SYSTEM:
            f |= SYSTEM
        if attrs & _WIN_READONLY:
            f |= READONLY
    elif name.startswith("."):
        f |= HIDDEN
    return f


class Merger:
    """Turns shard rows into dirs/files rows. Resumable: reloads folder ids from the build database."""

    def __init__(self, con: sqlite3.Connection, root: str):
        self.con = con
        self.root = root
        self.ids: dict[str, int] = {_key(p): i for i, p in con.execute("SELECT id, path FROM dirs")}
        self.cleaned = 0
        self._dir(root)

    def _dir(self, path: str) -> int:
        """Folder id for a path, creating it (and any missing parents) if needed. Parents get lower ids."""
        k = _key(path)
        got = self.ids.get(k)
        if got is not None:
            return got
        if k == _key(self.root):
            parent_id, name = None, ""
        else:
            parent = os.path.dirname(path)
            parent_id = self._dir(parent if parent != path else self.root)
            name = os.path.basename(path)
        cur = self.con.execute("INSERT INTO dirs(parent_id, name, path) VALUES (?,?,?)", (parent_id, name, path))
        self.ids[k] = cur.lastrowid
        return cur.lastrowid

    def merge_shard(self, shard: Path, batch: int = 20000) -> int:
        files, dir_updates, skips, n = [], [], [], 0
        with open(shard, encoding="utf-8", errors="surrogatepass") as f:
            for line in f:
                r = json.loads(line)
                if r[0] != "f":
                    path, c1 = clean(r[1])
                    skips.append((path, r[2]))
                    continue
                _, path, parent, name, is_dir, size, mtime, _ctime, attrs, is_link = r
                path, c1 = clean(path)
                parent, c2 = clean(parent)
                name, c3 = clean(name)
                self.cleaned += c1 or c2 or c3
                n += 1
                if is_dir and not is_link:
                    dir_updates.append((mtime, _flags(name, attrs, False), self._dir(path)))
                else:
                    files.append((self._dir(parent), name, 0 if is_link else size, mtime,
                                  _flags(name, attrs, is_link)))
                if len(files) >= batch:
                    self._flush(files, dir_updates)
        self._flush(files, dir_updates)
        if skips:
            self.con.executemany("INSERT INTO skipped(path, reason) VALUES (?, ?)", skips)
        return n

    def _flush(self, files: list, dir_updates: list) -> None:
        if files:
            self.con.executemany("INSERT INTO files(dir_id, name, size, mtime, flags) VALUES (?,?,?,?,?)", files)
            files.clear()
        if dir_updates:
            self.con.executemany("UPDATE dirs SET mtime=?, flags=? WHERE id=?", dir_updates)
            dir_updates.clear()


def build_rollups(con: sqlite3.Connection) -> None:
    """Per-folder totals (files, subfolders, size, newest change), summed up the tree."""
    rows = con.execute("SELECT id, parent_id, mtime FROM dirs ORDER BY id").fetchall()
    # id -> [parent, depth, files_direct, files_total, dirs_total, size_total, latest]
    d = {i: [p, 0, 0, 0, 0, 0, m] for i, p, m in rows}
    for i, p, _ in rows:  # parents have lower ids, so their depth is already known
        if p is not None and p in d:
            d[i][1] = d[p][1] + 1
    for dir_id, cnt, size, latest in con.execute(
            "SELECT dir_id, COUNT(*), COALESCE(SUM(size),0), MAX(mtime) FROM files WHERE flags & 1 = 0"
            " GROUP BY dir_id"):
        rec = d.get(dir_id)
        if rec is None:
            continue
        rec[2] = rec[3] = cnt
        rec[5] = size
        if latest is not None:
            rec[6] = latest if rec[6] is None else max(rec[6], latest)
    for i in sorted(d, reverse=True):  # children before parents
        rec = d[i]
        p = d.get(rec[0]) if rec[0] is not None else None
        if p is None:
            continue
        p[3] += rec[3]
        p[4] += rec[4] + 1
        p[5] += rec[5]
        if rec[6] is not None:
            p[6] = rec[6] if p[6] is None else max(p[6], rec[6])
    con.executemany(
        "UPDATE dirs SET depth=?, files_direct=?, files_total=?, dirs_total=?, size_total=?, latest_mtime=?"
        " WHERE id=?", [(r[1], r[2], r[3], r[4], r[5], r[6], i) for i, r in d.items()])


def finalize(con: sqlite3.Connection, root: str, started: int, units: int, cleaned: int = 0) -> None:
    build_rollups(con)
    con.executescript(INDEXES)
    files, size = con.execute(
        "SELECT COUNT(*), COALESCE(SUM(size),0) FROM files WHERE flags & 1 = 0").fetchone()
    folders = con.execute("SELECT COUNT(*) FROM dirs").fetchone()[0] - 1  # not counting the root
    skipped = con.execute("SELECT COUNT(*) FROM skipped").fetchone()[0]
    meta = {
        "root": root, "scan_started": started, "scan_finished": int(time.time()),
        "files": files, "folders": folders, "bytes": size, "skipped": skipped,
        "units": units, "schema": SCHEMA_VERSION, "names_cleaned": cleaned,
    }
    con.executemany("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
                    [(k, json.dumps(v)) for k, v in meta.items()])
    con.commit()


def carry_notes(con: sqlite3.Connection, old_index: Path, log=print) -> int:
    """Copy notes from the previous index so rescans never lose them.

    If the old index exists but its notes can't be read, it is kept as a backup instead of being lost.
    """
    if not old_index.exists():
        return 0
    try:
        old = sqlite3.connect(ro_uri(old_index), uri=True, timeout=30)
        try:
            rows = old.execute("SELECT path, author, note, created FROM notes").fetchall()
        finally:
            old.close()
    except sqlite3.Error as e:
        backup = old_index.with_name(old_index.stem + ".notes-backup" + old_index.suffix)
        try:
            shutil.copyfile(old_index, backup)
            log(f"Could not read notes from {old_index} ({e}); kept a copy at {backup}.")
        except OSError as e2:
            raise RuntimeError(f"Could not read notes from {old_index} ({e}) or back it up ({e2}); "
                               "not replacing it.") from e2
        return 0
    con.execute("DELETE FROM notes")
    con.executemany("INSERT INTO notes(path, author, note, created) VALUES (?,?,?,?)", rows)
    con.commit()
    return len(rows)
