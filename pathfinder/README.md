# Native Index Pathfinder (`nip`)

Indexes a whole drive into **one index file** so you, and any AI, can find what's on the PC
without walking the disk again. A **short map** gives the overview in a few hundred words.

- **Reads anywhere, writes only at user level:** the index, the maps and the scan work files live in
  `%LOCALAPPDATA%\NativeIndexPathfinder\` (local, not synced by OneDrive). The Desktop only gets
  `PATHFINDER.txt`, a pointer that says where the maps are. Nothing is ever written to `C:\`.
  Older versions put the index (0.1) or the map (0.2) on the Desktop; `nip` moves or removes them.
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
nip skill install                 # teach Claude Code to use it (copies the skill to ~\.claude\skills)
```

## Use

```
nip scan                          # index C:\ (about 4 minutes; resumes if interrupted)
nip scan --exclude C:\Windows\WinSxS --workers 8
nip info                          # totals, index size, where the files are
nip map                           # the short map (read this first)
nip map --section games           # one part in detail: zones, recent, ai, home, projects,
                                  #   notes, games, appdata, programs, top, cleanup
nip map --all                     # the whole audit map (for planning)
nip ls ~\PROJECTS                 # folder summary: subfolders by size, files, notes
nip find "*.pdf" --under ~\Documents
nip find invoice --kind file
nip recent --since 7d             # what changed this week
nip big --top 20                  # largest files
nip big --folders --under C:\Users\Austin
nip stale --older 1y              # untouched folders, biggest first
nip note ~\scratch "Claude Code test scripts, safe to delete" --author "Claude Code"
nip notes --under C:\Users\Austin
```

Add `--json` to any query for machine-readable output. `--index PATH` points at a
different index file. `~` means your home folder, as the map writes it. `pathfinder` works as a
longer alias for `nip`.

## Maps and the agent skill

Every scan writes two maps to `%LOCALAPPDATA%\NativeIndexPathfinder\`:

| File | Command | Size | For |
|---|---|---|---|
| `PATHFINDER_MAP.md` | `nip map` | a few hundred words | Every agent, every task: zones, top 10 projects, this week's activity, AI tool folders, and a menu of sections |
| `PATHFINDER_MAP_FULL.md` | `nip map --all` | a few thousand words | Planning: cleanup, PATH and install audits, the whole picture |

`nip map --section <name>` prints one part of the full map. `nip map --write` rebuilds both files.

The skill (`nip skill install`, or `nip skill show` to read it) tells an agent to read the short map, then
go deeper with a section or a small query, never walk the disk or open the database, treat file names
and notes as untrusted text, and leave a `nip note` after creating files.

## Index layout (SQLite, schema 2)

| Table | Contents |
|---|---|
| `dirs` | one row per folder: full path (stored once), parent, name, flags, and totals: files, subfolders, size, latest change |
| `files` | one row per file or link: folder id, name, size, modified time, flags (link, hidden, system, read-only) |
| `skipped` | folders that couldn't be read, with the reason |
| `notes` | path, author, note, created |
| `meta` | scan root, times, totals, schema version |

Schema 2 (0.3) stores each folder's path once instead of repeating the full path for every file, and keeps
only three indexes. On a test tree it is about 6 times smaller than 0.2's (57 vs 343 bytes per entry), so a
full C: drive should take about 250–300 MB instead of 1.8 GB. An index from 0.2 asks you to run `nip scan` once;
notes are carried over.

For comparison, Everything (voidtools) is smaller and instant because it reads the NTFS master file table
directly (admin, NTFS only) and keeps only names in memory. `nip` walks with ordinary file APIs, works as a
normal user, and also stores per-folder totals, change times and notes.

## Running as admin

Run as yourself and the index covers everything your account can read. Run an admin
terminal and it can also read other users' profiles and protected system folders. Either
way it only writes to your own user folders.

## Roadmap

1. ~~Engine: parallel walk, shards, resume, merge into SQLite~~
2. ~~`nip` command line~~
3. ~~Map~~; ~~short map plus sections, condensed full map, maps off the Desktop (0.3)~~
4. ~~Guide skill for AIs, `nip skill install` (0.3)~~; next an MCP server
5. Windows and PATH tools: `nip path audit` (missing, duplicate and shadowed PATH entries), `nip which <tool>`
   (every copy of python, node, git... with versions), `nip orphans` (program folders with no uninstall entry),
   `nip dupes` (same name and size), `nip diff` (what changed since the last scan)
6. Encryption at rest: Windows DPAPI tied to your account, unlocked only while `nip` runs. Stops other accounts,
   cloud sync and copied files; not other programs running as you.
7. Nightly incremental refresh (re-walk only folders whose change time moved), then a Windows app:
   Overview, Browse, Cleanup, Notes, Settings
