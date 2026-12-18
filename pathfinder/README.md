# Native Index Pathfinder (`nip`)

Indexes a whole drive into **one index file** so you, and any AI, can find what's on the PC
without walking the disk again. A short, readable **map goes on your Desktop**.

- **Reads anywhere, writes only at user level:** the index and scan work files live in
  `%LOCALAPPDATA%\NativeIndexPathfinder\` (local, not synced: the index is about 1.5–2 GB for a
  full drive), and the map goes to `Desktop\PATHFINDER_MAP.md`. Nothing is ever written to `C:\`.
  Versions before 0.2 put the index on the Desktop; `nip` moves it automatically.
- **Small parallel walks:** the drive is split into work units (`C:\Windows\*`,
  `C:\Users\*`, `C:\Program Files\*` and so on are split one level deeper), and several
  walkers run at once.
- **Crash-safe handoffs:** each finished unit is saved as a shard file. If the scan stops,
  run it again and it picks up where it left off. During the final merge, each shard
  **deletes itself** right after its rows are saved, and the work folder is deleted at the end.
- **Safe by default:** junctions and symlinks are recorded but never followed (no
  `Application Data` loops). Folders it can't open are logged, not fatal. Paths over 260
  characters work. OneDrive placeholders are not downloaded.
- **Notes:** anyone (you, or an AI) can attach a note to a path. Notes are kept across rescans.

## Install (Windows)

Needs Python 3.10+. No other packages.

```
cd pathfinder
py -m pip install .
```

## Use

```
nip scan                          # index C:\ (resumes if interrupted)
nip scan --exclude C:\Windows\WinSxS --workers 8
nip info                          # totals
nip ls C:\Users\Austin            # folder summary: subfolders by size, files, notes
nip find "*.pdf" --under C:\Users\Austin\Documents
nip find invoice --kind file
nip recent --since 7d             # what changed this week
nip big --top 20                  # largest files
nip big --folders --under C:\Users\Austin
nip stale --older 1y              # untouched folders, biggest first
nip note C:\Users\Austin\scratch "Claude Code test scripts, safe to delete" --author "Claude Code"
nip notes --under C:\Users\Austin
```

Add `--json` to any query for machine-readable output. `--index PATH` points at a
different index file. `pathfinder` works as a longer alias for `nip`.

## AI map and skill

Every scan also writes **`Desktop\PATHFINDER_MAP.md`**: a summary of a few thousand words that an AI can
read in one go. It covers zones, your user folders, detected projects (git, node, python, AI markers),
the last 7 days of activity, notes, games, app data, programs and cleanup candidates. Rebuild it any
time with `nip map` (`nip map --print` shows it on screen).

To teach Claude Code to use it, copy the skill into your skills folder:

```
xcopy /E /I skill\pathfinder %USERPROFILE%\.claude\skills\pathfinder
```

The skill tells an AI to read the map first, use small `nip` queries for detail, never walk the
disk, and leave a `nip note` after creating files.

## Index layout (SQLite)

| Table | Contents |
|---|---|
| `entries` | every file and folder: path, parent, name, ext, is_dir, size, mtime, ctime, attrs, is_link |
| `dirs` | per-folder totals: files, subfolders, size, latest change (used by `ls`, `big --folders`, `stale`) |
| `skipped` | folders that couldn't be read, with the reason |
| `notes` | path, author, note, created |
| `meta` | scan root, times, totals |

## Running as admin

Run as yourself and the index covers everything your account can read. Run an admin
terminal and it can also read other users' profiles and protected system folders. Either
way it only writes to your own user folders.

## Roadmap

1. ~~Engine: parallel walk, shards, resume, merge into SQLite~~
2. ~~`nip` command line~~
3. ~~AI map (`PATHFINDER_MAP.md`)~~
4. ~~Guide skill for AIs~~, then an MCP server
5. Windows app: Overview, Browse, Cleanup, Notes, Settings
6. Detecting AI-made files ("unclaimed" view) and nightly incremental refresh
