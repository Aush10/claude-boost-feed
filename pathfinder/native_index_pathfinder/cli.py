"""`nip` command line. Add --json to any query for machine-readable output."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from . import __version__, query
from .config import ScanConfig, default_index_path, default_root, default_work_dir, legacy_index_path
from .query import human_size, human_time


def _print_rows(rows: list[dict], as_json: bool, cols=("size", "mtime")) -> None:
    if as_json:
        print(json.dumps(rows, indent=1))
        return
    if not rows:
        print("(no results)")
        return
    for r in rows:
        bits = []
        if "size" in cols and "size" in r:
            bits.append(f"{human_size(r['size']):>9}")
        if "mtime" in cols and "mtime" in r:
            bits.append(human_time(r["mtime"]))
        if r.get("files_total") is not None:
            bits.append(f"{r['files_total']} files")
        tag = "/" if r.get("is_dir") else ""
        print("  ".join(bits + [r["path"] + tag]))


def cmd_scan(a) -> int:
    cfg = ScanConfig(
        root=Path(a.root) if a.root else default_root(),
        work_dir=Path(a.work) if a.work else default_work_dir(),
        index_path=Path(a.index) if a.index else default_index_path(),
        exclude=a.exclude or [],
    )
    if a.workers:
        cfg.workers = a.workers
    from .scanner import scan
    t0 = time.time()
    log = (lambda _m: None) if a.quiet else (lambda m: print(m, flush=True))
    scan(cfg, fresh=a.fresh, log=log)
    if not a.quiet:
        print(f"Done in {time.time() - t0:.0f}s")
    return 0


def cmd_find(a, con) -> None:
    _print_rows(query.find(con, a.pattern, a.under, a.kind, a.limit), a.json)


def cmd_ls(a, con) -> None:
    res = query.ls(con, a.path, a.limit)
    if a.json:
        print(json.dumps(res, indent=1))
        return
    f = res["folder"]
    print(f"{f['path']}  {f['files_total']} files, {f['dirs_total']} folders, "
          f"{human_size(f['size_total'])}, last change {human_time(f['latest_mtime'])}")
    for n in res["notes"]:
        print(f"  note ({n['author'] or 'unknown'}, {human_time(n['created'])}): {n['note']}")
    for d in res["subfolders"]:
        print(f"  {human_size(d['size_total']):>9}  {human_time(d['latest_mtime'])}  "
              f"{d['files_total']:>7} files  {os.path.basename(d['path'])}{os.sep}")
    for l in res["links"]:
        print(f"  {'link':>9}  {'':10}  {'':13}  {os.path.basename(l['path'])} (not followed)")
    for x in res["files"]:
        print(f"  {human_size(x['size']):>9}  {human_time(x['mtime'])}  {'':13}  {os.path.basename(x['path'])}")


def cmd_recent(a, con) -> None:
    _print_rows(query.recent(con, a.since, a.under, a.limit), a.json)


def cmd_big(a, con) -> None:
    _print_rows(query.big(con, a.top, a.under, a.folders, a.all), a.json)


def cmd_stale(a, con) -> None:
    _print_rows(query.stale(con, a.older, a.under, a.limit), a.json)


def cmd_notes(a, con) -> None:
    rows = query.notes(con, a.under, limit=a.limit)
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    for n in rows or []:
        print(f"{human_time(n['created'])}  {n['author'] or 'unknown':<14}  {n['path']}\n    {n['note']}")
    if not rows:
        print("(no notes)")


def cmd_info(a, con) -> None:
    res = query.info(con)
    from .config import map_paths
    res["index_file"] = str(a.index_file)
    res["index_mb"] = round(a.index_file.stat().st_size / 1048576, 1)
    core, full = map_paths(a.index_file)
    res["map_file"] = str(core) if core.exists() else None
    res["full_map_file"] = str(full) if full.exists() else None
    if a.json:
        print(json.dumps(res, indent=1))
        return
    print(f"Index of {res.get('root')}  (scanned {human_time(res.get('scan_finished'))})")
    print(f"  {res.get('files', 0):,} files, {res.get('folders', 0):,} folders, {human_size(res.get('bytes'))}")
    print(f"  {res.get('skipped', 0):,} folders skipped (no access), {res.get('notes', 0)} notes")
    print(f"  index file: {res['index_file']} ({res['index_mb']} MB)")
    print(f"  map file:   {res['map_file'] or '(not built yet: run nip map)'}")
    if res["full_map_file"]:
        print(f"  full map:   {res['full_map_file']}")
    print("  tables:     " + ", ".join(f"{t} {n:,}" for t, n in res["tables"].items()))


def migrate_legacy_index(log=print) -> None:
    """Move an index left on the (often OneDrive-synced) Desktop by earlier versions."""
    if os.environ.get("PATHFINDER_INDEX"):
        return
    new, old = default_index_path(), legacy_index_path()
    if new.exists() or not old.exists():
        return
    new.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(old, new)
    except OSError:
        import shutil
        try:
            shutil.move(str(old), str(new))
        except OSError as e:
            log(f"nip: could not move the index off the Desktop ({e}); using it where it is.")
            return
    log(f"nip: moved the index from {old} to {new} (large file, kept out of OneDrive).")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="nip", description="Native Index Pathfinder: index a drive, then ask it questions.")
    p.add_argument("--version", action="version", version=f"nip {__version__}")
    p.add_argument("--index", help="index file (default: %%LOCALAPPDATA%%\\NativeIndexPathfinder\\Pathfinder_Index.db)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="walk the drive and build the index (resumes if interrupted)")
    s.add_argument("--root", help="folder or drive to index (default: C:\\)")
    s.add_argument("--work", help="where shards go while scanning (default: %%LOCALAPPDATA%%\\NativeIndexPathfinder\\work)")
    s.add_argument("--workers", type=int, help="parallel walkers")
    s.add_argument("--exclude", action="append", help="folder to skip (repeatable)")
    s.add_argument("--fresh", action="store_true", help="ignore an unfinished scan and start over")
    s.add_argument("--quiet", action="store_true")

    def q(name, help_):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("--json", action="store_true", help="machine-readable output")
        return sp

    s = q("find", "find files or folders by name (glob like *.pdf, or plain text)")
    s.add_argument("pattern")
    s.add_argument("--under", help="only inside this folder")
    s.add_argument("--kind", choices=["any", "file", "dir"], default="any")
    s.add_argument("--limit", type=int, default=50)

    s = q("ls", "summarise a folder: subfolders with sizes, files, notes")
    s.add_argument("path")
    s.add_argument("--limit", type=int, default=50)

    s = q("recent", "files changed recently")
    s.add_argument("--since", default="7d", help="e.g. 12h, 7d, 2w, 6mo, 1y")
    s.add_argument("--under")
    s.add_argument("--limit", type=int, default=50)

    s = q("big", "largest files (or --folders)")
    s.add_argument("--top", type=int, default=20)
    s.add_argument("--under")
    s.add_argument("--folders", action="store_true")
    s.add_argument("--all", action="store_true", help="with --folders: also show pass-through parent folders")

    s = q("stale", "folders untouched for a long time, biggest first")
    s.add_argument("--older", default="1y")
    s.add_argument("--under")
    s.add_argument("--limit", type=int, default=30)

    s = sub.add_parser("note", help="attach a note to a path (who made it, what it is)")
    s.add_argument("path")
    s.add_argument("text")
    s.add_argument("--author", help="e.g. 'Claude Code', 'Austin'")

    s = q("notes", "list notes")
    s.add_argument("--under")
    s.add_argument("--limit", type=int, default=100)

    q("info", "index summary")

    s = sub.add_parser("map", help="print the short map (AI agents: read this first)")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--section", help="print one part in detail: " + ", ".join(_SECTION_NAMES))
    g.add_argument("--all", action="store_true", help="print the whole audit map (large; for planning)")
    g.add_argument("--write", action="store_true", help="rebuild the saved map files and say where they are")
    s.add_argument("--out", help="with --write: also save the full audit map to this file")

    s = sub.add_parser("skill", help="install the agent guide skill")
    s.add_argument("action", choices=["install", "show"])
    s.add_argument("--to", help="skills folder (default: ~/.claude/skills)")
    return p


_SECTION_NAMES = ("zones", "recent", "ai", "home", "projects", "notes", "games", "appdata", "programs", "top",
                  "cleanup")


def skill_source() -> Path:
    """The SKILL.md shipped inside the package."""
    return Path(__file__).with_name("skill") / "SKILL.md"


def cmd_skill(a) -> int:
    src = skill_source()
    if a.action == "show":
        sys.stdout.reconfigure(encoding="utf-8")
        print(src.read_text(encoding="utf-8"), end="")
        return 0
    dest = Path(a.to).expanduser() if a.to else Path.home() / ".claude" / "skills"
    target = dest / "pathfinder" / "SKILL.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"Installed the pathfinder skill to {target}")
    return 0


def cmd_map(a, index: Path) -> int:
    from . import mapgen
    if a.write:
        for line in mapgen.publish_maps(index):
            print(line)
        if a.out:
            con = query.open_index(index)
            try:
                Path(a.out).write_text(mapgen.build_full(con), encoding="utf-8")
            finally:
                con.close()
            print(f"Full audit map also saved to {a.out}")
        return 0
    sys.stdout.reconfigure(encoding="utf-8")
    print(mapgen.read_map(index, a.section, a.all), end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    if not a.index:
        migrate_legacy_index(lambda m: print(m, file=sys.stderr))
    if a.cmd == "scan":
        return cmd_scan(a)
    if a.cmd == "skill":
        return cmd_skill(a)
    index = Path(a.index) if a.index else default_index_path()
    try:
        if a.cmd == "map":
            return cmd_map(a, index)
        if a.cmd == "note":
            if not index.exists():  # don't create an empty index by accident
                raise FileNotFoundError(f"No index at {index}. Run `nip scan` first.")
            con = query.open_index(index, readonly=False)
            query.add_note(con, a.path, a.text, a.author)
            print(f"Noted {os.path.normpath(a.path)}")
            return 0
        con = query.open_index(index)
        a.index_file = index
        {"find": cmd_find, "ls": cmd_ls, "recent": cmd_recent, "big": cmd_big,
         "stale": cmd_stale, "notes": cmd_notes, "info": cmd_info}[a.cmd](a, con)
        return 0
    except query.OldIndexError as e:
        print(f"nip: {e}", file=sys.stderr)
        return 1
    except (FileNotFoundError, LookupError, ValueError) as e:
        print(f"nip: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
