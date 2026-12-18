import os
import sqlite3
import time
from pathlib import Path

import pytest

from native_index_pathfinder import query, scanner, walker
from native_index_pathfinder.config import ScanConfig
from native_index_pathfinder.manifest import DONE, MERGED, Manifest


def make_tree(root: Path) -> int:
    """Build a small fake drive. Returns the number of real entries (excluding the root)."""
    files = {
        "loose.txt": b"x",
        "Users/alice/Documents/report.pdf": b"a" * 1000,
        "Users/alice/Downloads/setup.exe": b"b" * 5000,
        "Users/bob/notes.md": b"c" * 10,
        "Projects/app/main.py": b"print()",
        "Projects/app/node_modules/lib/index.js": b"d" * 300,
        "Old/archive/2019.zip": b"e" * 4000,
    }
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    old = time.time() - 3 * 365 * 86400
    for p in [root / "Old/archive/2019.zip", root / "Old/archive", root / "Old"]:
        os.utime(p, (old, old))
    # A loop like Windows' "Application Data" junction: must be recorded, never followed.
    os.symlink(root / "Users", root / "Users/alice/LoopBack", target_is_directory=True)
    count = 0
    for _, dirs, fs in os.walk(root):
        count += len(dirs) + len(fs)
    return count


def cfg_for(tmp_path: Path) -> ScanConfig:
    return ScanConfig(root=tmp_path / "drive", work_dir=tmp_path / "work",
                      index_path=tmp_path / "Desktop" / "Pathfinder_Index.db", workers=4)


@pytest.fixture
def drive(tmp_path):
    (tmp_path / "drive").mkdir()
    return tmp_path / "drive", make_tree(tmp_path / "drive")


def test_scan_counts_every_entry_once(tmp_path, drive):
    root, expected = drive
    cfg = cfg_for(tmp_path)
    out = scanner.scan(cfg, log=lambda m: None)
    con = sqlite3.connect(out)
    total, distinct = con.execute("SELECT COUNT(*), COUNT(DISTINCT path) FROM entries").fetchone()
    assert total == distinct == expected
    assert not cfg.work_dir.exists(), "work dir and shards should delete themselves"


def test_symlink_recorded_not_followed(tmp_path, drive):
    root, _ = drive
    con = query.open_index(scanner.scan(cfg_for(tmp_path), log=lambda m: None))
    link = con.execute("SELECT is_link FROM entries WHERE name='LoopBack'").fetchone()
    assert link["is_link"] == 1
    assert con.execute("SELECT COUNT(*) FROM entries WHERE path LIKE '%LoopBack%LoopBack%'").fetchone()[0] == 0


def test_rollups(tmp_path, drive):
    root, _ = drive
    con = query.open_index(scanner.scan(cfg_for(tmp_path), log=lambda m: None))
    users = query.ls(con, str(root / "Users"))["folder"]
    assert users["files_total"] == 3
    assert users["size_total"] == 1000 + 5000 + 10
    top = query.ls(con, str(root))["folder"]
    assert top["files_total"] == 7


def test_queries(tmp_path, drive):
    root, _ = drive
    con = query.open_index(scanner.scan(cfg_for(tmp_path), log=lambda m: None))
    assert [r["path"] for r in query.find(con, "*.pdf")] == [str(root / "Users/alice/Documents/report.pdf")]
    assert len(query.find(con, "set", kind="file")) == 1
    assert query.big(con, top=1)[0]["path"].endswith("setup.exe")
    stale = [r["path"] for r in query.stale(con, "1y")]
    assert stale == [str(root / "Old")], "only the top-most stale folder is listed"
    assert all("Old" not in r["path"] for r in query.recent(con, "7d"))
    under = query.find(con, "*", under=str(root / "Projects"), kind="file")
    assert len(under) == 2


def test_resume_after_crash(tmp_path, drive, monkeypatch):
    root, expected = drive
    cfg = cfg_for(tmp_path)
    real = walker.write_shard
    calls = {"n": 0}

    def flaky(unit, shard_dir, exclude=None):
        calls["n"] += 1
        if calls["n"] == 3:
            raise RuntimeError("simulated crash")
        return real(unit, shard_dir, exclude)

    monkeypatch.setattr(scanner, "write_shard", flaky)
    with pytest.raises(SystemExit):
        scanner.scan(cfg, log=lambda m: None)
    m = Manifest.load(cfg.work_dir / "manifest.json")
    done_before = len(m.units(DONE))
    assert done_before >= 1

    monkeypatch.setattr(scanner, "write_shard", real)
    walked = []
    monkeypatch.setattr(scanner, "write_shard", lambda u, d, e=None: (walked.append(u), real(u, d, e))[1])
    out = scanner.scan(cfg, log=lambda m: None)
    assert len(walked) == 1, "only the failed unit is walked again"
    con = sqlite3.connect(out)
    assert con.execute("SELECT COUNT(*) FROM entries").fetchone()[0] == expected


def test_resume_mid_merge(tmp_path, drive, monkeypatch):
    """A crash during the hand-up must not lose or duplicate rows."""
    root, expected = drive
    cfg = cfg_for(tmp_path)
    from native_index_pathfinder import db
    real_merge = db.merge_shard
    calls = {"n": 0}

    def crashing(con, shard, batch=20000):
        calls["n"] += 1
        if calls["n"] == 2:
            raise KeyboardInterrupt
        return real_merge(con, shard, batch)

    monkeypatch.setattr(db, "merge_shard", crashing)
    with pytest.raises(KeyboardInterrupt):
        scanner.scan(cfg, log=lambda m: None)
    assert len(Manifest.load(cfg.work_dir / "manifest.json").units(MERGED)) == 1
    monkeypatch.setattr(db, "merge_shard", real_merge)
    out = scanner.scan(cfg, log=lambda m: None)
    con = sqlite3.connect(out)
    total, distinct = con.execute("SELECT COUNT(*), COUNT(DISTINCT path) FROM entries").fetchone()
    assert total == distinct == expected


def test_notes_survive_rescan(tmp_path, drive):
    root, _ = drive
    cfg = cfg_for(tmp_path)
    out = scanner.scan(cfg, log=lambda m: None)
    con = query.open_index(out, readonly=False)
    query.add_note(con, str(root / "Projects/app"), "scratch app from Claude, safe to delete", "Claude Code")
    con.close()
    out = scanner.scan(cfg, log=lambda m: None)
    con = query.open_index(out)
    n = query.notes(con)
    assert len(n) == 1 and n[0]["author"] == "Claude Code"
    assert query.ls(con, str(root / "Projects/app"))["notes"][0]["note"].startswith("scratch")


def test_exclude(tmp_path, drive):
    root, _ = drive
    cfg = cfg_for(tmp_path)
    cfg.exclude = [str(root / "Projects/app/node_modules")]
    con = query.open_index(scanner.scan(cfg, log=lambda m: None))
    assert query.find(con, "index.js") == []
    # The excluded folder itself is still listed, just not walked into.
    assert len(query.find(con, "node_modules", kind="dir")) == 1


@pytest.mark.skipif(os.name != "nt" and os.geteuid() == 0, reason="root can read everything")
def test_unreadable_folder_is_logged(tmp_path, drive):
    root, _ = drive
    locked = root / "Users/bob"
    locked.chmod(0)
    try:
        con = query.open_index(scanner.scan(cfg_for(tmp_path), log=lambda m: None))
        assert con.execute("SELECT COUNT(*) FROM skipped").fetchone()[0] >= 1
    finally:
        locked.chmod(0o755)


def test_duration_parse():
    assert query.parse_duration("7d") == 7 * 86400
    assert query.parse_duration("6mo") == 180 * 86400
    with pytest.raises(ValueError):
        query.parse_duration("7 days")


def test_big_folders_collapses_chains(tmp_path):
    root = tmp_path / "drive"
    for rel, n in {"Steam/steamapps/common/GameA/data.pak": 9000, "Steam/steamapps/common/GameB/data.pak": 8000,
                   "VMs/disk.vdi": 7000, "Small/a.txt": 10}.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x" * n)
    con = query.open_index(scanner.scan(cfg_for(tmp_path), log=lambda m: None))
    paths = [os.path.relpath(r["path"], root) for r in query.big(con, top=4, folders=True)]
    assert paths == [os.path.join("Steam", "steamapps", "common"), os.path.join("Steam", "steamapps", "common", "GameA"),
                     os.path.join("Steam", "steamapps", "common", "GameB"), "VMs"]
    full = [os.path.relpath(r["path"], root) for r in query.big(con, top=3, folders=True, all_levels=True)]
    assert full == ["Steam", os.path.join("Steam", "steamapps"), os.path.join("Steam", "steamapps", "common")]


def make_windows_like(root: Path) -> None:
    now = time.time()
    files = {
        "Windows/System32/kernel32.dll": 3000,
        "Program Files/Mozilla Firefox/firefox.exe": 2000,
        "Program Files (x86)/Steam/steam.exe": 100,
        "Program Files (x86)/Steam/steamapps/common/Fallout76/Data/a.ba2": 9000,
        "Program Files (x86)/Steam/steamapps/common/Darktide/bundle/b": 7000,
        "Users/Austin/Documents/resume.docx": 50,
        "Users/Austin/Desktop/notes.txt": 5,
        "Users/Austin/workbench/bot/package.json": 10,
        "Users/Austin/workbench/bot/node_modules/x/index.js": 4000,
        "Users/Austin/workbench/bot/examples/demo/package.json": 10,
        "Users/Austin/workbench/agent/CLAUDE.md": 10,
        "Users/Austin/workbench/helper/claude.md": 10,  # lowercase: crashed `nip map` on Windows
        "Users/Austin/workbench/agent/.git/HEAD": 10,
        "Users/Austin/AppData/Local/Google/Chrome/cache.bin": 6000,
        "Users/Public/x.txt": 1,
        "pagefile.sys": 8000,
        # Regressions from a real drive:
        "Users/Austin/.claude/settings.json": 10,          # home is not a project
        "Users/Austin/CLAUDE.md": 10,
        "Users/Austin/.vscode/extensions/ext/package.json": 10,  # tool folders are not projects
        "Users/Austin/.codex/sessions/s.jsonl": 500,          # AI tool folder
        "Users/Austin/AppData/Local/Claude-Data/x": 300,
        "Users/Austin/PROJECTS/site/package.json": 10,
        "Users/Austin/PROJECTS/site/build/lib/out.js": 10,
        "Users/Austin/AppData/Local/Temp/big.tmp": 2000,
        "Users/Austin/AppData/Local/Epic Games/EOSOverlay/o.dll": 10,
        "Program Files (x86)/Epic Games/Launcher/l.exe": 300,
        "Program Files/Epic Games/DeathStranding/ds.pak": 5000,
        "$Recycle.Bin/S-1-5/deleted.bin": 3000,
    }
    for rel, n in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x" * n)
    old = now - 2 * 365 * 86400
    for p in (root / "Program Files (x86)/Steam/steamapps/common/Darktide").rglob("*"):
        os.utime(p, (old, old))


def test_ai_map(tmp_path, monkeypatch):
    from native_index_pathfinder import mapgen
    monkeypatch.setattr(mapgen, "YEAR", 365 * 86400)
    root = tmp_path / "drive"
    make_windows_like(root)
    cfg = cfg_for(tmp_path)
    out = scanner.scan(cfg, log=lambda m: None)
    con = query.open_index(out)
    text = (out.parent / "PATHFINDER_MAP.md").read_text(encoding="utf-8")
    sep = os.sep
    home = str(root / "Users" / "Austin")
    projects = text.split("### Projects")[1].split("\n## ")[0]
    # The home folder (which has .claude and CLAUDE.md) is not a project; tool folders aren't either.
    assert f"- {home}  [" not in projects and ".vscode" not in projects
    assert f"PROJECTS{sep}site  [node]" in projects
    # Recent activity is grouped by project, not by every subfolder.
    recent = text.split("## Recent activity")[1].split("\n## ")[0]
    assert f"site{sep}build" not in recent and f"PROJECTS{sep}site  " in recent
    # AI tools get their own section.
    ai = text.split("## AI tools")[1].split("\n## ")[0]
    assert ".codex" in ai and "Claude-Data" in ai
    # Hidden folders are summarised on one line, not listed as user folders.
    assert "Hidden tool/config folders" in text and f"- .vscode{sep}" not in text
    # Epic: launcher and AppData are not games; the Epic game is a game, not a program.
    games = text.split("## Games")[1].split("\n## ")[0]
    assert "DeathStranding" in games and "Launcher" not in games and "EOSOverlay" not in games
    progs = text.split("## Programs")[1].split("\n## ")[0]
    assert f"Program Files{sep}Epic Games" not in progs.replace(f"Program Files (x86){sep}Epic Games", "")
    # Quick wins and stale games.
    cleanup = text.split("## Cleanup candidates")[1]
    assert "Recycle Bin" not in cleanup or "Recycle Bin:" in cleanup
    assert "Darktide:" in cleanup
    assert "## How to use this map (for AI)" in text
    assert "nip note" in text
    # Games listed one per game; Steam not repeated in Programs.
    assert "Fallout76" in games and "Darktide" in games
    assert "Mozilla Firefox" in progs and "Steam" not in progs
    # Projects detected, nested sub-project folded in, AI marker and dependency size reported.
    assert "[node]" in projects and "+1 sub-projects" in projects and "dependencies/caches/.git" in projects
    assert "[AI, git]" in projects
    assert "helper  [AI]" in projects
    assert "demo" not in projects
    # AppData summarised separately; Public is not treated as a person.
    assert "Local" + os.sep + "Google" in text
    assert "Your files: " + str(root / "Users" / "Public") not in text
    assert len(text.split()) < 5000
    con.close()


def test_info_shows_location_and_tables(tmp_path, drive, capsys):
    from native_index_pathfinder.cli import main
    out = scanner.scan(cfg_for(tmp_path), log=lambda m: None)
    assert main(["--index", str(out), "info"]) == 0
    text = capsys.readouterr().out
    assert f"index file: {out}" in text and "PATHFINDER_MAP.md" in text
    assert "entries " in text and "dirs " in text and "notes 0" in text


def test_default_index_kept_off_desktop_and_legacy_moved(tmp_path, monkeypatch, capsys):
    from native_index_pathfinder import cli, config
    home = tmp_path / "home"
    (home / "Desktop").mkdir(parents=True)
    monkeypatch.setattr(config.Path, "home", classmethod(lambda cls: home))
    for var in ("PATHFINDER_INDEX", "PATHFINDER_MAP", "OneDrive"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "local"))
    assert home / "Desktop" not in config.default_index_path().parents
    assert config.default_map_path().parent == home / "Desktop"
    assert scanner.map_path(config.default_index_path()) == config.default_map_path()

    # An index left on the Desktop by an older version is moved, and still answers queries.
    (tmp_path / "drive").mkdir()
    make_tree(tmp_path / "drive")
    legacy = config.legacy_index_path()
    scanner.scan(ScanConfig(root=tmp_path / "drive", work_dir=tmp_path / "work", index_path=legacy),
                 log=lambda m: None)
    assert cli.main(["info"]) == 0
    assert not legacy.exists() and config.default_index_path().exists()
    assert "moved the index" in capsys.readouterr().err


def test_scan_skips_its_own_work_dir(tmp_path):
    root = tmp_path / "drive"
    make_tree(root)
    cfg = ScanConfig(root=root, work_dir=root / "Users" / "alice" / "work", index_path=tmp_path / "idx.db")
    con = query.open_index(scanner.scan(cfg, log=lambda m: None))
    assert query.find(con, "*.jsonl*") == [] and query.find(con, "manifest*") == []
