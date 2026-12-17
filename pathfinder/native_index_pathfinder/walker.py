"""Planning and walking. Reads only; writes shard files into the work dir.

A work unit is either:
  * "shallow": list one folder's direct children, no descent; or
  * "tree":    record everything beneath a folder (not the folder itself).
The parent's shallow unit records the folder entry itself, so nothing is counted twice.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat as stat_mod
from dataclasses import dataclass
from pathlib import Path

from .config import IS_WINDOWS, SPLIT_DEEPER

FILE_ATTRIBUTE_REPARSE_POINT = 0x400


@dataclass(frozen=True)
class Unit:
    path: str
    mode: str  # "shallow" | "tree"

    @property
    def id(self) -> str:
        return hashlib.sha1(f"{self.mode}|{self.path}".encode("utf-8", "surrogatepass")).hexdigest()[:16]


def _long(path: str) -> str:
    """Use the \\\\?\\ prefix on Windows so paths over 260 characters work."""
    if IS_WINDOWS and not path.startswith("\\\\?\\"):
        if path.startswith("\\\\"):
            return "\\\\?\\UNC\\" + path[2:]
        return "\\\\?\\" + path
    return path


def _short(path: str) -> str:
    if IS_WINDOWS:
        if path.startswith("\\\\?\\UNC\\"):
            return "\\\\" + path[8:]
        if path.startswith("\\\\?\\"):
            return path[4:]
    return path


def _norm(path: str) -> str:
    return os.path.normcase(os.path.normpath(path))


def _is_reparse(entry: os.DirEntry, st: os.stat_result | None) -> bool:
    """Junctions, symlinks and other reparse points are recorded but never followed."""
    try:
        if entry.is_symlink():
            return True
        if hasattr(entry, "is_junction") and entry.is_junction():
            return True
    except OSError:
        return True
    attrs = getattr(st, "st_file_attributes", 0) if st is not None else 0
    return bool(attrs & FILE_ATTRIBUTE_REPARSE_POINT)


def _is_dir(entry: os.DirEntry) -> bool:
    try:
        return entry.is_dir(follow_symlinks=False)
    except OSError:
        return False


def _record(entry: os.DirEntry, parent: str) -> tuple[list, bool]:
    """Return (row, descend). Row: ["f", path, parent, name, is_dir, size, mtime, ctime, attrs, is_link]."""
    st = None
    try:
        st = entry.stat(follow_symlinks=False)
    except OSError:
        pass
    is_link = _is_reparse(entry, st)
    is_dir = _is_dir(entry)
    if st is not None:
        size = 0 if is_dir else st.st_size
        mtime = int(st.st_mtime)
        ctime = int(getattr(st, "st_birthtime", st.st_ctime))
        attrs = getattr(st, "st_file_attributes", None)
        if attrs is None:
            attrs = stat_mod.S_IMODE(st.st_mode)
    else:
        size = mtime = ctime = attrs = None
    path = os.path.join(parent, entry.name)
    row = ["f", path, parent, entry.name, int(is_dir), size, mtime, ctime, attrs, int(is_link)]
    return row, (is_dir and not is_link)


def iter_unit(unit: Unit, exclude: set[str] | None = None):
    """Yield rows for a unit. Skipped folders yield ["s", path, reason]."""
    exclude = exclude or set()
    stack = [unit.path]
    while stack:
        folder = stack.pop()
        try:
            it = os.scandir(_long(folder))
        except OSError as e:
            yield ["s", folder, f"{type(e).__name__}: {e.strerror or e}"]
            continue
        with it:
            while True:
                try:
                    entry = next(it)
                except StopIteration:
                    break
                except OSError as e:
                    yield ["s", folder, f"{type(e).__name__}: {e.strerror or e}"]
                    break
                row, descend = _record(entry, folder)
                yield row
                if descend and unit.mode == "tree" and _norm(row[1]) not in exclude:
                    stack.append(row[1])


def write_shard(unit: Unit, shard_dir: Path, exclude: set[str] | None = None) -> tuple[Path, int]:
    """Walk a unit into <id>.jsonl. Written as .tmp then renamed, so a shard on disk is always complete."""
    shard_dir.mkdir(parents=True, exist_ok=True)
    final = shard_dir / f"{unit.id}.jsonl"
    tmp = shard_dir / f"{unit.id}.jsonl.tmp"
    count = 0
    with open(tmp, "w", encoding="utf-8", errors="surrogatepass", newline="\n") as f:
        for row in iter_unit(unit, exclude):
            f.write(json.dumps(row, ensure_ascii=False))
            f.write("\n")
            count += 1
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, final)
    return final, count


def _child_dirs(folder: str, exclude: set[str]) -> list[str] | None:
    try:
        with os.scandir(_long(folder)) as it:
            out = []
            for entry in it:
                if not _is_dir(entry):
                    continue
                try:
                    st = entry.stat(follow_symlinks=False)
                except OSError:
                    st = None
                if _is_reparse(entry, st):
                    continue
                path = os.path.join(folder, entry.name)
                if _norm(path) not in exclude:
                    out.append(path)
            return sorted(out)
    except OSError:
        return None


def plan_units(root: str, exclude: set[str] | None = None) -> list[Unit]:
    """Split the drive into small units. Big top-level folders are split one level deeper."""
    exclude = exclude or set()
    root = _short(root)
    units = [Unit(root, "shallow")]
    for top in _child_dirs(root, exclude) or []:
        if os.path.basename(top).lower() in SPLIT_DEEPER:
            subs = _child_dirs(top, exclude)
            if subs is None:  # cannot list it: let a tree unit record the failure
                units.append(Unit(top, "tree"))
                continue
            units.append(Unit(top, "shallow"))
            units.extend(Unit(s, "tree") for s in subs)
        else:
            units.append(Unit(top, "tree"))
    return units
