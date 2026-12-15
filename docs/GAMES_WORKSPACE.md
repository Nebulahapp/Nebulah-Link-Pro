# Games workspace — UI 15 / Trial 15

Games now leads with a saved collection instead of a path browser. This is a local
development build. No console was contacted during implementation; host tests do
not establish Windows COM, browser layout or Xbox compatibility.

Trial 13 collapses duplicate known XEX filenames and game launchers with matching
measured SHA-256 and size. Available HDD paths take precedence over mirror copies.
It preserves per-device selection, recognized components outside the five collection
folders, known-component classification and staged executable upload checkpoints. See
[Component catalogue and upload checks](COMPONENT_CATALOG.md) for source evidence,
measured hashes, confirmation rules and the current rollback snapshot.

## Use the library

1. Restart this project's bridge and hard-refresh with **Ctrl+F5**. Connect the
   console and open **Games**.
2. Choose **Scan / resync library** to discover accessible storage and scan all roots in
   one bounded job. You can instead select a discovered root in the storage dropdown.
   Game folders remain Games, Plugins, Homebrew, Apps and Emulators immediately
   below roots. Recognized apps/services can appear elsewhere on discovered storage.
   Selecting one device starts directory discovery without executable downloads.
   No HDD/USB assignment is assumed. The explicit scan identifies selected unread
   launchers, rather than every XEX member of a game.
   When Neighborhood reports both the generic `USB:` mount and numbered USB mounts,
   Games scans and displays the numbered paths. The current-title `GAME:` mount and
   roots named for known stealth services are also omitted from the physical install
   library when another root exists. Other file tools can still browse those roots;
   previously saved observations are not deleted. This is a library display rule,
   not a claim that every similarly named root maps to a particular physical device.
3. Folder names provide initial hints. A successful game inspection automatically
   tries community title names and covers. Only Title IDs leave the PC for lookup.
   The existing SQLite cache keeps up
   to 2,000 names and 200 covers. Missing artwork does not erase a cached title.
   Selecting a storage root alone keeps browsing quick; use **Scan / resync library**
   to identify new launchers and fetch metadata.
4. Use **Organize** to name one location, choose a category, mark a favorite and
   label its launch mode. Plugins and Stealth Server cannot have title-launch modes. Folder names provide
   initial category hints. User labels do not establish title identity or verification.
5. Browse counted categories, Favorites, Recent launches, format filters and
   List/Covers. The first 100 installs render initially; **Show more** adds 100 at a
   time. Existing shortcuts remain under **Saved shortcuts**.
6. Choose **Launch** on a card. Multiple selected entries require choosing the exact path.
   The normal fresh inspection dialog still requires confirmation and a short-lived
   single-use ticket. Cached metadata never authorizes a launch.
7. Expand **Trainers, title updates & mods** on a game card and choose **Find installed
   content**. This checks the console only when requested. An unread XEX is first
   inspected for its Title ID. File candidates appear in four groups with paths
   and sizes. No result claims an active title update or compatible trainer.
8. **Your library** places **Identify unread games** and **Remove unread games** beside
   **Refresh library**. Remove unread games previews the number of game launchers without a successful
   XEX inspection in the selected storage. Confirm to remove only those local
   library records and their labels. It never deletes console files, and a later
   rescan can rediscover them. Validated game entries and other app categories stay.

Exact filenames remain in entry details; category, user-selected mode and measured
disc number remain visible on cards. Do not infer
game mode or GSC support from `default_mp.xex`. ISO/GOD candidates retain their
disclaimer and have no launch, conversion or deletion actions.

## Physical install catalogue

RustyBox distinguishes a typed game library from its general file inventory. Its
scanner creates ISO-file or GOD-title-folder items. Its Games query requires
ISO/GOD entries with Title IDs and excludes measured non-game content types;
DLC, updates and general files do not become games. It does not supply an extracted-XEX game scanner. Nebulah
adapts the package/file distinction to the existing Neighborhood XEX workflow.

The core now returns an authoritative `items` catalogue:

- An install folder has one card. `default.xex` is its initial launcher. Without
  that filename, a known component launcher or sole saved XEX can provide a
  nonstandard launcher. Ambiguous unknown launchers require explicit selection.
  Title ID alone never merges installs. Game launchers with matching saved SHA-256
  and size display once, including copies at different paths or with different filenames.
  Changed or uninspected files stay separate. This compares launcher bytes, not all game assets.
- Other XEXs in an install and nested helper installs stay out of the collection
  and bulk identification. A named `Disc 2`/`Disc2`/`Disk 2` folder can remain a
  separate install. Storage roots and collection folders such as `Games` and
  `Homebrew` do not suppress their child installs when they contain a launcher.
- Backup, cache, data, assets, DLC, saves, updates, title-update and system-update
  folders, hidden folders and `.data` folders are excluded automatically. These
  are display/discovery rules, not proof that any file is unused or safe to remove.
- Collection folders and exact known-component hints categorize Games, Homebrew,
  Emulators, Apps, Plugins and Stealth Server before optional
  online lookup. Confirmed DLL/plugin XEXs are separate plugin items, named from
  their file or explicit label. Uninspected files in a `Plugins` folder are not
  silently treated as games. Inspect them through Plugins to confirm their type.
- Copies of the same known component and XEX filename display once, case-insensitively.
  An available `Hdd:\` copy wins, followed by the shallowest path and alphabetical
  path order. No drive or mirror mapping is inferred. Known-name preference does
  not require matching hashes and never grants security trust. Distinct filename
  variants such as `RPC.xex` and `XRPC.xex` remain distinct.
  The selected copy supplies its labels, favorite and launch entries. Other copies
  remain saved in the raw inventory. Selecting a device applies this rule within
  that device, so its local copy remains visible even when HDD has another copy.
- **Choose another launch file → Show saved XEX files** fetches the full saved
  inventory only on request. Give the chosen file a name, category, mode or favorite
  through Organize to include it explicitly. An alternate in the same folder stays
  on that install's card. To register a file not yet saved, use the folder browser
  to inspect it first, or run explicit file discovery in Companion tools.
  Unknown custom launchers stay within the five-folder collection scope.
  Recognized components can appear outside those folders.

Games requests `library/list {view: "installs"}`. The response includes only selected
entry records and relevant cached covers, not all auxiliary file metadata or legacy
copy groups. Bulk identification uses only the catalogue's selected title entries.
An empty catalogue stays empty; the browser does not rebuild cards from raw files.
Old cached discoveries are filtered immediately after restart without deleting or
clearing the index. Recognized outside-folder apps/services are now included.
Known duplicates are suppressed immediately. Game copies collapse once actual
inspection snapshots establish matching SHA-256 and size; use **Identify unread games**
to measure unread copies. Listing does not hash remote files automatically.
Physical Games scans prefer `default.xex` and retain recognized
component launchers. They skip package child folders except named discs. Advanced file discovery retains
the raw inventory workflow.

These decisions use saved observations and conservative folder conventions, not a
live dashboard inventory or proof of active use, complete games or compatibility.
Incomplete scans may leave classification ambiguous. Explicit labels can recover
a legitimate custom launcher within the five-folder scope, including one under
an excluded support folder. Every launch
still measures current bytes and uses the existing confirmation and single-use ticket.

## Installed extras discovery

Trial 14 adds a bounded read-only lookup for one saved game. It checks `Mods`,
`Mod Menus`, `ModMenus`, `Trainers`, `Title Updates` and `TitleUpdates` beside that
game's launcher, plus clearly named trainer or mod-menu files in the game folder.
After measuring a nonzero Title ID, it also checks:

- `User/Trainers/{TitleID}` below any saved, recognized Aurora installation on
  discovered storage, including trainer subfolders.
- `Content/0000000000000000/{TitleID}/000B0000` and `JTAG/{TitleID}` on discovered
  roots. All results are file candidates. Matching a folder is not STFS validation
  or proof that Aurora registered or enabled a title update.

The lookup visits at most 48 folders and returns at most 120 file entries. It
reports incomplete discovery when those bounds are reached or a listed folder
cannot be read. Missing Title ID leaves only game-folder results. Discovery does
not inspect package bytes, enumerate Aurora's serial-keyed title-update cache,
read Aurora's database, fetch online catalogs or activate any content.

Research basis: [Aurora's Title Update Enabler](https://github.com/XboxUnity/AuroraScripts/blob/master/UtilityScripts/TitleUpdateEnabler/Main.lua)
stores registered and active updates separately; [Aurora's TU Downloader](https://github.com/XboxUnity/AuroraScripts/blob/master/UtilityScripts/TUDownloader/Main.lua)
places managed backups in a serial-keyed Aurora cache and records the intended
live path. [x360tm's documented local layout](https://github.com/WB2024/WBs360StudioTui)
uses Aurora `User/Trainers/{TitleID}` and `JTAG/{TitleID}` for trainers/mods.
[Xenia Canary's FAQ](https://github.com/xenia-canary/xenia-canary/wiki/FAQ)
documents the `000B0000` content folder for title updates. These sources support
folder discovery only; none verifies a specific file found on this console.

## Trial 15: health and content previews

**Storage health & matching copies** probes every discovered root and preserves
saved observations for roots that are no longer attached. Matching copies compare
saved measured XEX SHA-256 and size; the bridge does not reread bytes or delete
files. A matching launcher does not prove matching game assets.

After **Find installed content**, **Inspect update** reads one discovered package,
up to 128 MiB. The bridge checks the STFS header and `000B0000` content type,
returns a measured package hash, and compares Title ID and Media ID with the
saved game inspection when present. It cannot verify signatures, payloads,
installation, active status or compatibility.

**Preview content placement** takes a local file name and size. It displays the
exact game-folder destination for Mods, Mod Menus or Trainers, folder existence,
name conflicts and free space where Neighborhood reports it. It does not create
folders, upload, install or activate the file. Trainer placement is storage only;
it does not register a trainer with Aurora.

**Quick Find** searches saved install names, Title IDs and paths with Ctrl+K
(Command+K on macOS). Selecting a result opens Games filtered to that path.
On narrow screens, **Menu** opens the workspace navigation.

## Limits and failures

- One scan shares the existing 1,000-folder, 2,000-result and 30-minute limits across
  all selected roots. Depth is 0–12, default 6. Earlier observations are retained;
  incomplete or failed scans never delete old records.
- XEX discovery lists up to eight queued folders per Neighborhood adapter session.
  This cuts process and COM startup overhead on broad collections. Each folder is
  still listed and checked separately; unreadable folders count as incomplete.
  XEX byte inspection and online title lookup remain separate bounded steps.
- Identification runs serially, with at most 100 new XEX reads, 512 MiB of listed
  XEX bytes and 30 minutes per pass. Individual inspection remains limited to
  64 MiB. Use **Identify unread games** again to continue a large collection.
- Opted-in fetching attempts at most 100 distinct Title IDs per pass. Cached
  successful titles are reused, including titles without artwork. Up to 2,000 names
  and 200 covers persist; evicting artwork preserves title names. Failed lookups
  are not repeatedly retried during this browser session; use explicit lookup in
  Game preview or Companion tools to retry them.
- Cancel stops after the active Neighborhood batch of at most eight folders. Console switching and session
  expiry invalidate old results. A recovery hold stops further console operations.
- The maintainer traced the earlier upload freeze to a separate console-side issue.
  Transfers remain limited to 128 MiB per file. Partial-file deletion remains
  unavailable on the existing COM cleanup path.

## Plugin implementation started

Plugins has a dedicated inspected-file collection and explicit Neighborhood
capability report, alongside module observation and repository registrations.
**Inspect plugin** reads the current remote XEX bytes and requires the DLL/plugin
flag. It records measured hash and size and reports the reviewed-build result;
API callers can supply an expected build ID. It creates no title-launch ticket.

Saved inspection, module observation and repository registration are separate facts.
Loaded filenames do not establish responding plugin handlers. A matching reviewed
hash does not establish compatibility. The adapter reports runtime load/unload,
slots and installation unavailable, and rejects those requests before any console
call. Unimplemented operations have no enabled production controls.

RustyBox revision `7e46630244edfc3db823b842d5a0ec719bf25cb3` uses categorized content
and explicit file-install previews. That is not evidence of a Neighborhood runtime
loader. Trial 15 supplies a read-only destination plan and structural title-update
header inspection. Actual installation still needs actual-byte review, a no-overwrite
transfer, verification and hardware evidence. Runtime loading needs a tested
capability adapter. Trainer and GSC activation cannot be inferred from filenames.

References: [Games view](https://github.com/WB2024/RustyBox/blob/7e46630244edfc3db823b842d5a0ec719bf25cb3/web/js/pages/games.js),
[Library kinds](https://github.com/WB2024/RustyBox/blob/7e46630244edfc3db823b842d5a0ec719bf25cb3/docs/libraries.md),
[Package scanner](https://github.com/WB2024/RustyBox/blob/7e46630244edfc3db823b842d5a0ec719bf25cb3/src/library/scan.rs),
[Games query](https://github.com/WB2024/RustyBox/blob/7e46630244edfc3db823b842d5a0ec719bf25cb3/src/library/mod.rs#L697),
[Content workflow](https://github.com/WB2024/RustyBox/blob/7e46630244edfc3db823b842d5a0ec719bf25cb3/docs/content-and-updates.md),
[Install planning](https://github.com/WB2024/RustyBox/blob/7e46630244edfc3db823b842d5a0ec719bf25cb3/src/content/install.rs).
No upstream code, artwork or proprietary SDK material was copied into the app.

## Persistence and rollback

`library_labels` is an additive, target-scoped table. The existing four-column
`library` table remains compatible with old readers and writers. Rescans preserve
labels across case changes and inspection invalidation. Clearing the saved library
clears that target's labels and snapshots, never console files. `game-data.json`
includes labels as display data, separate from reviewed registries. The live
`.local` database was checked read-only for path/size discovery evidence in Trial 12.
Trial 13 does not read or change that database during implementation and requires no migration.

Trial 14 sources are backed up in `Backup/game-addons-20261006T203043`.
Restore corresponding files after stopping the bridge to revert the extras view;
remove the added `bridge/game_addons.py` and `tests/test_game_addons.py`. The
feature adds no database schema or console-file changes.

Trial 12 sources are backed up in `Backup/library-duplicates-20261006T201634`.
To revert duplicate suppression, stop the bridge and restore corresponding files
from that snapshot. Preserve `.local`; no console file or saved record is removed.

The previous Trial 10 source was backed up in `Backup/physical-library-20261006T125429`. To roll
back, stop the bridge and restore corresponding source files from that backup.
Remove the new `tests/test_physical_library.py` when reverting this slice's source.
Keep current `.local`; this slice adds no database columns or tables. The public
main branch now includes this slice; use the saved source backup for rollback.

## Hardware and browser acceptance

Host verification on October 6, 2026: **263 Python tests and 88 JavaScript tests
passed**, plus syntax checks for `app.js`, `companion.js`, `session.js` and
`theme.js`. HTML inspection found no duplicate IDs, mismatched tags or unclosed
tags. Tests use synthetic adapters/files and temporary databases. Browser rendering
and real console checks were not performed during this change and remain pending.

- Complete the README-linked console smoke checklist before stable promotion.
- Scan discovered HDD/USB roots with Ethernet connected. Check shared limits,
  cancellation, unavailable folders and retained observations.
- Identify two real installs, optionally fetch names/covers, label entries differently
  and check persistence after browser refresh and bridge restart.
- Confirm a cluttered install shows one card and only its selected launcher is read.
  Select a real alternate explicitly and confirm it stays on the same card. Check
  backup/support exclusions, unknown root dashboards, recognized root apps,
  custom homebrew and separate discs. Switch HDD/USB devices and confirm all
  categories and launch paths belong to the selected device.
  Launch each selected path through fresh inspection and explicit confirmation.
- Confirm mirrored Aurora/provider/plugin filenames select an existing HDD path
  in All storage, while individual USB selection shows its own copy. Check
  duplicate game launchers collapse after identification and changed bytes remain
  distinct. No console file should be deleted or launched by this filtering.
- Check desktop/phone layouts, long names/paths, 100-plus groups, filters and failed
  artwork. Folder hints must remain useful before optional online lookup.
- Inspect a known plugin and a title XEX through Plugins. The title must be refused;
  the plugin must never gain title-launch or runtime-load controls.
- Open extras for an inspected game and one unread game. Check Aurora trainers,
  local mods and `000B0000` candidates on discovered HDD/USB roots; verify a
  different Title ID is never matched. Confirm no download, installation,
  trainer activation or title-update activation occurs.
- Switch consoles and expire the session during work. Late responses must not
  restore prior records or continue identification.

## Dash artwork sync and folder transfer (host implementation)

The Games scan already resolves bounded Title IDs through the pinned community
metadata source on the PC. File transfer can now copy those cached JPEG covers
to an explicitly selected Dash XEX folder under `Media/Covers`. The optional
after-scan checkbox lasts for the current browser session; it rechecks the
selected folder and never infers a durable destination from a USB alias.
The console Dash reloads newly copied art from its Settings page.

Folder uploads create missing directories under a discovered console root and
reuse the existing per-file SHA-256 readback and no-overwrite protocol. Folder
downloads use the Chrome/Edge folder picker and save each verified file without
replacing existing PC files. Limits are 200 files, eight nested levels, 512 MiB
total, and 128 MiB per file. A failure stops the batch; completed files remain.
Host tests pass, but real Neighborhood directory creation and folder transfer
still need console acceptance before this is called stable.

