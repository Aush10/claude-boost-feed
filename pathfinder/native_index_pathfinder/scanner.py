"""Runs a scan: plan -> parallel small walks (shards) -> merge (shards self-delete) -> one index file."""
from __future__ import annotations

import os
import shutil
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

from . import db
from .config import ScanConfig
from .manifest import DONE, FAILED, MERGED, PENDING, Manifest
from .walker import Unit, _norm, plan_units, write_shard

Log = Callable[[str], None]


def _same_root(a: str, b: str) -> bool:
    return _norm(a) == _norm(b)


def scan(cfg: ScanConfig, fresh: bool = False, log: Log = print) -> Path:
    root = os.path.abspath(str(cfg.root))
    work = Path(cfg.work_dir)
    # Never index our own scratch files.
    exclude = {_norm(os.path.abspath(p)) for p in list(cfg.exclude) + [str(work)]}
    shards = work / "shards"
    manifest_path = work / "manifest.json"
    building = work / "building.db"

    manifest = None if fresh else Manifest.load(manifest_path)
    if manifest and not _same_root(manifest.root, root):
        log(f"Previous unfinished scan was for {manifest.root}; starting over.")
        manifest = None
    if manifest is None:
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        units = plan_units(root, exclude)
        manifest = Manifest.create(manifest_path, root, units)
        log(f"Planned {len(units)} work units under {root}")
    else:
        log(f"Resuming scan: {manifest.counts()}")
    started = manifest.data["created"]

    # Phase 1: small walks in parallel. Each finished shard is a checkpoint.
    pending = manifest.units(PENDING) + manifest.units(FAILED)
    for u in manifest.units(DONE):  # shard was lost (e.g. deleted by hand): walk again
        if not (shards / f"{u.id}.jsonl").exists():
            pending.append(u)
    total, finished = len(pending), 0
    t0 = time.time()
    if pending:
        with ThreadPoolExecutor(max_workers=cfg.workers) as pool:
            futures = {pool.submit(write_shard, u, shards, exclude): u for u in pending}
            for fut in as_completed(futures):
                u = futures[fut]
                try:
                    _, rows = fut.result()
                    manifest.set(u, DONE, rows=rows)
                except Exception as e:  # unexpected; unit is retried on the next run
                    manifest.set(u, FAILED, error=f"{type(e).__name__}: {e}")
                    log(f"  unit failed: {u.path}: {e}")
                manifest.save()
                finished += 1
                if finished % 25 == 0 or finished == total:
                    log(f"  walked {finished}/{total} units ({time.time() - t0:.0f}s)")

    failed = manifest.units(FAILED)
    if failed:
        log(f"{len(failed)} unit(s) failed; run the scan again to retry them. Not building the index yet.")
        raise SystemExit(2)

    # Phase 2: hand shards up into one database. Each shard is deleted right after its rows commit.
    con = db.connect(building, wal=True)
    try:
        for u in manifest.units(DONE):
            shard = shards / f"{u.id}.jsonl"
            db.merge_shard(con, shard)
            con.commit()
            manifest.set(u, MERGED)
            manifest.save()
            shard.unlink()
        log("Building folder summaries and search indexes...")
        db.finalize(con, root, started, len(manifest.data["units"]))
        target = Path(cfg.index_path)
        db.carry_notes(con, target)
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        con.execute("PRAGMA journal_mode=DELETE")
    finally:
        con.close()

    final = _install(building, Path(cfg.index_path), log)
    shutil.rmtree(work, ignore_errors=True)
    log(f"Index written to {final}")
    try:
        from .mapgen import write_map
        from .query import open_index
        con = open_index(final)
        try:
            log(f"AI map written to {write_map(con, map_path(final), final)}")
        finally:
            con.close()
    except Exception as e:  # the index is the main product; a map failure must not lose it
        log(f"Could not write the AI map ({type(e).__name__}: {e}); run `nip map` to retry.")
    return final


def map_path(index: Path) -> Path:
    """The default index's map goes on the Desktop; any other index keeps its map beside it."""
    from .config import MAP_FILE_NAME, default_index_path, default_map_path
    if Path(index) == default_index_path():
        return default_map_path()
    return Path(index).with_name(MAP_FILE_NAME)


def _install(src: Path, target: Path, log: Log) -> Path:
    """Move the finished index into place, keeping the previous one if it is locked."""
    target.parent.mkdir(parents=True, exist_ok=True)
    staged = target.with_name(target.stem + ".new" + target.suffix)
    shutil.copyfile(src, staged)
    for attempt in range(5):
        try:
            os.replace(staged, target)
            return target
        except PermissionError:
            time.sleep(1 + attempt)
    log(f"{target} is open in another program; new index saved as {staged}")
    return staged
