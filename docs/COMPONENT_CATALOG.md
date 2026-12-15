# Component identification and upload checkpoints — Trial 13

Updated October 6, 2026. This is a local testing build. Classification, byte
identity, review and hardware compatibility are separate facts.

## Library scope and display

The Games storage selector uses the same discovered roots as Console storage,
plus **All discovered storage**. Selecting a root starts a bounded directory scan and loads only that root’s
physical library. It does not download executables or fetch online metadata.
**All discovered storage** reloads the combined saved library; **Scan for games**
scans all discovered roots when that option is selected. Quick drive changes
cancel the old job between operations and serialize the latest selection. Root
matching is case-insensitive, and late results cannot restore the previous device. No HDD/USB mapping is assumed.

Automatic game discovery and unknown custom apps use `Games`, `Plugins`,
`Homebrew`, `Apps` and `Emulators` immediately below a discovered storage root.
Recognized component files also appear outside those folders, including root-level
Nfinite/xbGuard, Aurora in its own folder and DashLaunch under DL30. This follows
the user's revised selection after diagnosing excluded existing installs.
A nested `Other\Games` folder does not admit unknown games. Labels cannot widen
that rule. Unknown helper XEXs, support/cache folders and nested package helpers
stay excluded. Known folder aliases match the launcher's direct parent, so
`Aurora\tools\default.xex` does not become another Aurora install.
Existing inventory records, shortcuts and console files remain preserved.

Trial 13 suppresses copies of the same recognized component and XEX filename,
case-insensitively. An observed `Hdd:\` path wins over other roots; ties use the
shallowest path and then alphabetical path order. No HDD location or emulated-root
mapping is guessed. Distinct filename variants such as RPC/XRPC remain distinct.
This chooses a display copy even if its saved hash differs; it does not establish
byte identity, publisher authenticity or security trust.
Game installs with matching measured launcher SHA-256 and size show once.
Uninspected or size-invalidated observations stay separate until identification.
This compares XEX launchers, not every file in the game package. Device filtering
happens first, so each selected device can show its own copy. Only the preferred
copy's labels and launch entries are shown; other copies and labels remain in the
raw saved inventory. No listing-triggered console reads or deletion are added.

Each install keeps its primary launcher and explicitly selected alternates.
Friendly names and categories lead the card; exact filenames, paths and measured
hashes remain in entry details. Auxiliary executables stay outside the collection
unless explicitly selected. Known plugin/stealth hints have no title-launch
controls and are skipped by bulk game identification. Actual DLL/plugin flags
also block title launches, regardless of names. Known app/emulator entries do
not trigger bulk community lookup for shared homebrew Title IDs.

## Classification sources

`registry/components.json` is the offline classification catalogue. Its 17 entries
use exact filenames or known folder names paired with specific launcher names.
They are hints, not signature checks, trusted builds or proof of loaded modules.
An unknown helper such as `AuroraHelper.xex` does not match Aurora. A generic
`launch.xex` matches DashLaunch only inside its known folder aliases.

| Display category | Initial entries | Source evidence |
| --- | --- | --- |
| Homebrew | Aurora, Freestyle Dash | [XboxUnity developers](https://github.com/XboxUnity), [Freestyle source](https://github.com/XboxUnity/freestyledash) |
| Homebrew | DashLaunch; DL30 folder alias | [J-Runner DashLaunch configuration](https://github.com/X360Tools/J-Runner-Pro/blob/master/J-Runner/DashLaunch/DashLaunch.cs). DL30 is the user's supplied folder alias. |
| Homebrew | XeLLLaunch | [XeLLLaunch2 author repository](https://github.com/mitchellwaite/XellLaunch2) |
| Homebrew | TimeFixer | [Author repository](https://github.com/DerfJagged/TimeFixer) |
| Homebrew | XeXMenu, XM360, Simple 360 NAND Flasher | [xecli developer's homebrew guide](https://github.com/SaveEditors/xecli/blob/94fc19530610a3f3797afd2e6ae9dc2d1b3ef56b/wiki/Homebrew-and-USB.md) |
| Emulators | Snes360 | [Snes360 enhanced source](https://github.com/frankischilling/snes360-enhanced) |
| Plugins | XBDM, JRPC, JRPC2, XRPC/RPC, XDRPC | [py-xbdm plugin/RPC documentation](https://github.com/XeCrippy/py-xbdm), [xbdm.py JRPC transport](https://github.com/MobCat/xbdm.py) |
| Stealth Server | Nfinite | [Provider site](https://nfinite.live/) |
| Stealth Server | xbGuard | [Provider site](https://xbguard.live/) |
| Stealth Server | Tethered Live | [Provider site](https://tethered.live/) |

`xmdb` and `teathered` are user-supplied spelling aliases. They do not prove byte
identity. RPC/XRPC filename hints do not establish interchangeable protocols.
Provider marketing claims about bans, safety and uptime are not accepted as
review evidence. Additional apps and emulators can use their collection folder
category without a catalogue entry; new aliases require documented sources.

## Measured hashes

One complete public XEX blob was obtained for measurement, without execution or
redistribution. The observation is stored separately from the reviewed registry:

| Field | Observed value |
| --- | --- |
| Component | XeLLLaunch |
| Asset | `Assets/XellLaunch/default.xex` |
| Bytes | 26,624 |
| SHA-256 | `414492ce7ded99d9d8efe7e35407168cdf4f357c0b4bbff0cf6f27e473a7b2ec` |
| Git blob SHA-1 | `2607a33d289729db12657db7e5ce67451441fb0a` |
| Pinned mirror commit | `94fc19530610a3f3797afd2e6ae9dc2d1b3ef56b` |
| State | Observed; unreviewed; no hardware test |

The SHA-256 and size were measured from the complete base64-decoded blob. Git
blob SHA-1 was independently recomputed using Git's blob header and compared
with the pinned tree. [Asset provenance](https://github.com/SaveEditors/xecli/blob/94fc19530610a3f3797afd2e6ae9dc2d1b3ef56b/Assets/XellLaunch/default.xex)
establishes a mirror observation, not original publisher provenance or a source
build relationship. An exact observation can identify renamed files but grants
no review status or install eligibility. No binary is bundled.

Other entries have no executable hashes yet. No values were invented or copied
from archive checksums. The TimeFixer release exposes a ZIP digest; that is not
the executable digest and was not enrolled. `registry/catalog.json` remains empty:
no real build has completed documented review and hardware acceptance.

## Manual executable upload

1. Choose a destination and confirm it in File transfer. Existing files cannot
   be overwritten. All bytes stage on the PC before a console upload begins.
2. The bridge rehashes the staged file. A `.xex`, `.dll`, or any renamed file with
   `XEX2` magic requires structural inspection, limited to 64 MiB. Invalid structure,
   changed bytes, unavailable catalogues, revocations and selected-build mismatch
   fail before a console write.
3. The browser shows actual SHA-256, byte size, structural type, component hint
   and reviewed-registry status. Confirm this report separately. Unknown/candidate
   bytes remain explicitly unreviewed; this is a user-requested storage upload,
   not the reviewed repository installer. Cancelling sends nothing to the console.
4. Confirmation uses a job-bound, short-lived, single-use token. It expires after
   120 seconds and cannot survive cancellation, reconnect or bridge restart.
   Bytes and both review catalogues are checked again immediately before sending.
5. Upload uses the existing temporary `.part`, full console read-back SHA-256 and
   no-overwrite rename. Review catalogues and staged bytes are checked again before
   rename. A new revocation or changed catalogue blocks finalization; any remote
   partial remains reported for explicit recovery. Nothing loads or launches.

The optional API `build_id` binds a manual upload to a selected registry build.
Unknown selected IDs and hash/size mismatches cannot be bypassed by confirmation.
Future repository installation retains the stricter exact-reviewed-selected-build
gate in [registry instructions](../registry/README.md). Structural validation and
digest matching do not prove publisher authenticity, safety or compatibility.

Ordinary non-executable uploads keep their existing transfer flow and 128 MiB
limit. Executable checkpoint confirmation never authorizes private console reads.

## Verification and remaining acceptance

Host checks: 242 Python tests, 82 JavaScript tests, and shipped JavaScript syntax
checks pass. Fixtures remain inside tests. No real console was contacted and no
browser rendering was verified during this change. The previous Trial 12 read-only check of saved
path/size records confirmed classification of existing HDD Aurora, DashLaunch,
XeLLLaunch, XM360, Nfinite, xbGuard and RPC/debug module entries. Saved records
do not prove current presence, compatibility or active use. No private fields
were read and the live database was not changed. Complete the README hardware
smoke checklist and desktop/phone checks before stable promotion.

Check all five folders on real discovered roots, recognized root-level apps,
known-name hints versus measured DLL flags, multi-entry games, plugin/stealth
launch rejection, consent cancellation/expiry, and upload read-back. The maintainer
later traced the reported upload freeze to a separate console-side issue.
Check mirrored known filenames, measured duplicate game launchers, differing
hashes, unread copies, and root-scoped canonical selection on real hardware.

Pre-fix sources are in `Backup/library-duplicates-20261006T201634`. To roll back,
stop the bridge and restore its corresponding files. Preserve `.local`; this fix
adds no database schema changes. Trial 11 sources before the storage fix remain
in `Backup/storage-library-20261006T195701`. The earlier Trial 11 snapshot and rollback
instructions remain in `Backup/known-library-20261006T132034`.

