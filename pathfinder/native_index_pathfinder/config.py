"""Default locations. Pathfinder reads anywhere but writes only to user-level paths."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
APP_DIR_NAME = "NativeIndexPathfinder"
INDEX_FILE_NAME = "Pathfinder_Index.db"
MAP_FILE_NAME = "PATHFINDER_MAP.md"
FULL_MAP_FILE_NAME = "PATHFINDER_MAP_FULL.md"
POINTER_FILE_NAME = "PATHFINDER.txt"

# Top-level folders big enough to split one level deeper into separate work units.
SPLIT_DEEPER = {
    "windows", "program files", "program files (x86)", "programdata", "users",
    # Unix equivalents, so the same logic works when testing off Windows.
    "usr", "home", "var", "opt",
}


def default_root() -> Path:
    if IS_WINDOWS:
        return Path(os.environ.get("SystemDrive", "C:") + "\\")
    return Path("/")


def app_dir() -> Path:
    """Local, user-writable, never synced by OneDrive."""
    if IS_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    else:
        base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / APP_DIR_NAME


def default_work_dir() -> Path:
    """Where shards and the manifest live while a scan runs."""
    return app_dir() / "work"


def desktop_dir() -> Path:
    desktop = Path.home() / "Desktop"
    if IS_WINDOWS:
        onedrive = os.environ.get("OneDrive")
        if onedrive and (Path(onedrive) / "Desktop").is_dir():
            desktop = Path(onedrive) / "Desktop"
    return desktop


def default_index_path() -> Path:
    """The index database. Kept out of the Desktop: it is large and OneDrive would sync it."""
    override = os.environ.get("PATHFINDER_INDEX")
    return Path(override) if override else app_dir() / INDEX_FILE_NAME


def legacy_index_path() -> Path:
    """Where versions before 0.2 put the index."""
    return desktop_dir() / INDEX_FILE_NAME


def default_map_path() -> Path:
    """The core map. Kept local (not on the OneDrive-synced Desktop): it lists folder names and sizes."""
    override = os.environ.get("PATHFINDER_MAP")
    return Path(override) if override else app_dir() / MAP_FILE_NAME


def map_paths(index: Path) -> tuple[Path, Path]:
    """(core map, full audit map) for an index. The default index uses the app folder; others sit beside it."""
    index = Path(index)
    core = default_map_path() if index == default_index_path() else index.with_name(MAP_FILE_NAME)
    return core, core.with_name(FULL_MAP_FILE_NAME)


def pointer_path() -> Path:
    """A small Desktop note saying where the maps are. Holds no drive data."""
    return desktop_dir() / POINTER_FILE_NAME


@dataclass
class ScanConfig:
    root: Path = field(default_factory=default_root)
    work_dir: Path = field(default_factory=default_work_dir)
    index_path: Path = field(default_factory=default_index_path)
    workers: int = max(4, min(16, (os.cpu_count() or 4)))
    exclude: list[str] = field(default_factory=list)  # absolute paths to skip entirely
