# Unified library and copy grouping

Trial 10: Games now displays the core physical `items` catalogue and selected launch
entries. The raw file/copy-group contract described below remains available for
advanced inventory callers. See [Games workspace](GAMES_WORKSPACE.md).

This local feature extends the existing Neighborhood scanner and Games page.
It does not add a cloud connection, FTP adapter, download service or conversion
tool. No RustyBox code or artwork is bundled.

## Implemented behavior

- Games combines saved XEX discoveries and opted-in ISO/GOD layout candidates
  for the selected console. Search covers cached title names, Title IDs and
  locations. Filters include format, multiple copies and uninspected files.
- An explicit **Read metadata** downloads and structurally inspects that XEX
  through the existing server path. Its measured SHA-256, size, timestamp,
  plugin flag and allowlisted execution metadata survive browser refresh and
  bridge restart. Library listing itself performs no console or Internet reads.
- Copies group only when filename, nonzero Title ID and Media ID, file/base
  versions, disc number and disc count match. Separate executable names, media,
  versions and discs stay separate. Each location retains its own inspection,
  timestamp and actions. Matching headers do not prove identical bytes or a
  complete game. There is no best-copy recommendation or delete action.
- Cached community title names and covers are display data. Listing does not
  fetch them automatically or turn them into executable trust.
- ISO/GOD candidates retain the discovery disclaimer and have no inspection,
  launch, conversion or delete controls. XEX launches still require fresh server
  validation and a short-lived single-use ticket. DLL/plugin title launches
  remain blocked.
- A rescan with a changed listed size invalidates that file's saved inspection.
  The same listed size does not establish unchanged bytes. Historical records
  do not prove current availability. Failed scans do not delete old records.
- Console changes clear files, groups and covers. Late list/inspection responses
  from the old connection cannot repopulate the Games library.

## Data preservation and rollback

The migration only adds `library_inspections` and a case-insensitive lookup index.
The existing four-column `library` table and its records remain compatible with
older readers and writers. Initialization is idempotent. The JSON snapshot gains
an additive `library_inspections` collection. It is local saved data, not a trust
catalog. Rescans normalize the affected path's casing to avoid false extra copies.
The existing 2,000-record limit also bounds inspection records.

Before this change, source and `.local` were copied to
`Backup/unified-library-20261006T174227Z`. The live saved data was not migrated by
the agent; the bridge applies the additive schema when the workspace opens.

For rollback, stop the bridge and restore the changed source files from that
backup: `bridge/companion.py`, `bridge/server.py`, `bridge/game_data.py`,
`dist/app.js`, `dist/style.css`, `tests/game_candidates.test.cjs`, `README.md`,
`API.md` and `docs/RUSTYBOX_TRIAL.md`. The new module, tests and this document can
remain inert. Keep current `.local` data: the older code ignores the additive
table, and restoring its saved-data backup would discard later user work. No
schema contraction or automatic saved-data rollback is part of this feature.

## Local acceptance

Automated tests use temporary SQLite stores and synthetic XEX bytes. They check
identity boundaries, target isolation, old-schema preservation, migration retry,
size invalidation, restart persistence, shared cover payloads, per-copy actions,
plugin rejection, disclaimer boundaries and late-response clearing. They do not
establish console compatibility or game completeness.

After stopping any transfer, restart the bridge and hard-refresh the browser
with **Ctrl+F5**. On your console:

1. Scan a selected XEX folder and open Games. Confirm opening the library does
   not download every executable automatically.
2. Use **Read metadata** on two copies of the same named executable. Confirm
   the matching copies form one group, retain separate locations, and remain
   visible after refresh/restart. Compare the displayed measured hashes yourself.
3. Check that different modes, media, versions and discs remain separate.
4. Use each location's **Validate & launch**. Confirm the normal fresh validation
   and confirmation flow appears before any launch.
5. Rescan after changing an executable's size; its saved inspection must clear.
6. Opt into ISO/GOD discovery from Companion tools, accept the disclaimer, and
   confirm candidates appear with no conversion, launch or delete actions.
7. Switch consoles and test phone list/cover layouts. Keep Ethernet connected.

Hardware acceptance of this new slice remains pending. The existing transfer
cleanup/recovery hardware limitations in the [README](../README.md) remain open.

