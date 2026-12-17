"""Default locations. Pathfinder reads anywhere but writes only to user-level paths."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
APP_DIR_NAME = "NativeIndexPathfinder"
INDEX_FILE_NAME = "Pathfinder_Index.db"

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


def default_work_dir() -> Path:
    """Where shards and the manifest live while a scan runs (user-writable)."""
    if IS_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / APP_DIR_NAME / "work"
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / APP_DIR_NAME / "work"


def default_index_path() -> Path:
    """The single index file, written to the Desktop."""
    override = os.environ.get("PATHFINDER_INDEX")
    if override:
        return Path(override)
    desktop = Path.home() / "Desktop"
    if IS_WINDOWS:
        # Honour OneDrive-redirected Desktops when present.
        onedrive = os.environ.get("OneDrive")
        if onedrive and (Path(onedrive) / "Desktop").is_dir():
            desktop = Path(onedrive) / "Desktop"
    return desktop / INDEX_FILE_NAME


@dataclass
class ScanConfig:
    root: Path = field(default_factory=default_root)
    work_dir: Path = field(default_factory=default_work_dir)
    index_path: Path = field(default_factory=default_index_path)
    workers: int = max(4, min(16, (os.cpu_count() or 4)))
    exclude: list[str] = field(default_factory=list)  # absolute paths to skip entirely
