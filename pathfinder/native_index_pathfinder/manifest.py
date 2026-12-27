"""The scan manifest: which units are pending, walked (shard on disk) or merged."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from .walker import Unit

PENDING, DONE, MERGED, FAILED = "pending", "done", "merged", "failed"


class Manifest:
    def __init__(self, path: Path, data: dict):
        self.path = path
        self.data = data

    @classmethod
    def create(cls, path: Path, root: str, units: list[Unit]) -> "Manifest":
        data = {
            "root": root,
            "created": int(time.time()),
            "units": {u.id: {"path": u.path, "mode": u.mode, "status": PENDING, "rows": 0} for u in units},
        }
        m = cls(path, data)
        m.save()
        return m

    @classmethod
    def load(cls, path: Path) -> "Manifest | None":
        try:
            return cls(path, json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return None

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)

    @property
    def root(self) -> str:
        return self.data["root"]

    def units(self, status: str | None = None) -> list[Unit]:
        return [Unit(u["path"], u["mode"]) for u in self.data["units"].values()
                if status is None or u["status"] == status]

    def set(self, unit: Unit, status: str, rows: int | None = None, error: str | None = None) -> None:
        rec = self.data["units"][unit.id]
        rec["status"] = status
        if rows is not None:
            rec["rows"] = rows
        if error:
            rec["error"] = error

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for u in self.data["units"].values():
            out[u["status"]] = out.get(u["status"], 0) + 1
        return out
