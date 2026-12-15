# Local API v0.1

All operations are `POST /api/<action>`, `Content-Type: application/json`, `Authorization: Bearer <pairing-token>`. The bridge requires the exact same `Origin` as its own HTTP host. The mobile browser receives the app from that same host. Tokens rotate on bridge restart and are not persisted in the UI. One console target is active per bridge instance; connecting changes it for all clients and invalidates outstanding launch tickets.

`launcher/settings` reads the Windows launcher preferences; `launcher/save` accepts exactly `{"phone_access":bool,"browser":"default"|"chrome","open_browser":bool}`. Both require a paired browser on the bridge PC, work before console connection, and never contact Neighborhood. The settings live only in `.local/launcher-settings.json` and apply on the next `Start Nebulah Link.cmd` start. Phone access still uses a private PC address and Phone PIN; the firewall utility remains a separate administrator action.

| Action | Request | Response |
|---|---|---|
| `connect` | `{ "target": "" }` | `type`, `kernel`, discovered `drives`, `temperatures`, `current_title` |
| `status` | `{}` | same explicit status allowlist |
| `console/power` | `{ "mode": "warm" \| "cold" \| "shutdown", "confirmed": true }` | accepted mode and reconnect-required state |
| `console/notify` | `{ "message": "<1–80 printable ASCII characters>", "confirmed": true }` | `{ "accepted": true }` when JRPC2 accepts the command |
| `console/screenshot` | `{}` | One on-demand PNG framebuffer (`png` base64, `width`, `height`) from the connected XBDM console |
| `controller/capabilities` | `{}` | Whether a loaded Companion protocol v4 supports browser input |
| `controller/pulse` | `{ "button": "<up, down, left, right, a, b, x, y, lb, rb, back, or start>" }` | Accepted 160 ms user 0 pulse and physical or virtual mode |
| `console/storage-compare` | `{}` | Read-only direct XBDM and Neighborhood storage roots, plus differences or an unavailable direct probe |
| `browse` | `{ "path": "<discovered root or directory>" }` | `files`: name, directory, size |
| `validate` | `{ "path": "<absolute XEX path>" }` | valid, plugin, hash, checks, ticket |
| `launch` | `{ "ticket": "<validation ticket>" }` | `{ "accepted": true }` |
| `rte/status` | `{}` | Running Title ID, XEX path, unique module name/base/size and supported read lengths |
| `rte/read` | `{ "title_id": "<8 hex>", "module_base": "0x<8 hex>", "address": "0x<8 hex>", "length": 4 \| 8 \| 16 \| 32 }` | Address, length and uppercase hexadecimal bytes |

Tickets expire in 120 seconds, are single use, and bind to the inspected path/hash and active connection. Launch re-reads and revalidates the file. A successful response means the adapter accepted the command, not that the game finished booting. Plugin XEXs never receive a usable launch ticket. No generic COM/raw command endpoint exists.

`console/power` requires the same paired session and an explicit confirmation for every call. Warm and cold reboot use fixed XBDM `magicboot` commands. Shutdown requires JRPC2's fixed shutdown command; there is no remote power-on command. Accepted commands clear the bridge's console connection, tickets and managed-module state. Reconnect after reboot. A lost response is uncertain; the bridge pauses power retries until you check the console and explicitly confirm recovery.

`console/notify` sends one bounded, hex-encoded message through JRPC2's XNotify operation. It never accepts raw console commands. Acceptance does not prove that the Xbox displayed the notification; confirm that on the console. Browser system notifications still require HTTPS or a secure browser context on a LAN phone, while in-app temperature toasts work over local HTTP.

`console/storage-compare` refreshes Neighborhood's available roots, then opens one bounded direct XBDM `drivelist` session on the connected target. XBDM may report an inaccessible root that Neighborhood filtered out. It changes no console files or adapter selection. An unavailable direct probe is distinct from an empty, complete root list. This comparison requires real-console acceptance before direct XBDM can be used as an alternative storage backend.

`console/screenshot` checks the XBDM frame metadata, reads one bounded framebuffer and returns an in-memory PNG. The bridge does not save the frame; HTTP responses use `Cache-Control: no-store`. The Console page clears its image on disconnect. A frame may show private on-screen content, so capture only when needed.

`controller/pulse` uses the separately capability-gated Companion adapter. It does not use title launch or expose arbitrary input masks. Acceptance means the console input hook observed a poll, not that the running title changed state. Virtual navigation has been observed on Dash; game navigation is not yet verified. An active Companion input hook blocks module unload until cold reboot.

`rte/status` uses fresh console status and a direct XBDM module listing. It succeeds only when the current Title ID and one matching XEX module have valid bounds. `rte/read` accepts only a four-byte-aligned address inside that module and a 4–32 byte length. It checks the Title ID and module before and after the bounded read, then returns bytes only if both still match. `rte/poke-preview` and `rte/poke-apply` are paused for the public beta pending a live write trial; both reject requests before console I/O. No arbitrary-command operation exists. The UI does not persist read bytes.

`console/launch-ini` reads DashLaunch 3.21's exported `ldata.iniPathSel` through read-only XBDM memory calls, then checks discovered storage roots for `launch.ini`. It returns an active path and measured root-file copies only when the selector, version, active root and active file all verify. It does not return INI contents or raw memory. `console/launch-ini-switch` requires the selected root path, its current SHA-256, and `confirmed: true`; it rechecks the active source and file, calls DashLaunch `dlaunchForceIniLoad` for that root, then rereads the active source and hash. This switches runtime options only. It does not change boot priority or reload existing plugins. Unknown DashLaunch layouts fail closed.

`console/launch-ini/plugins` reads only the five `[Plugins]` paths from the verified active file and compares their filenames with the current module inventory. A filename match does not prove source path or bytes. `console/launch-ini/plugins/preview` is paused for the public beta, as is `/save`; both reject before console I/O. The retained experimental design takes `{"slots":["...", "", ...]}` with exactly five paths; changed nonempty entries must be discovered XEX files structurally marked as DLL/plugins. It rejects revoked or mismatched reviewed builds and verifies any `Usb0:` to `Usb:` alias by actual bytes. It returns a single-use preview token, measured source hash, exact changes and inspection status. `console/launch-ini/plugins/save` takes `{"preview":"...","confirmed":true}` within 90 seconds. It rereads the active source and changed XEX bytes, stages a replacement, preserves a uniquely named `.bak` copy on the console, and checks the final file. An uncertain result must be inspected in Neighborhood before reboot or retry. Editing `Flash:\launch.ini` is disabled. Neither operation loads or unloads a running module; configured slots apply at next boot.

Errors are JSON `{ "error": "..." }`; 400 validation/adapter rejection, 401 invalid token, 403 wrong Host/Origin, 502 unavailable local adapter, 504 timeout. Raw console exceptions and arbitrary COM objects are never returned.

`stream360/start` accepts `{console_ip}` (private IPv4) after a Neighborhood
connection and opens the local TCP 36000 receiver. `stream360/status` returns
allowlisted listener/connection state, packet counts, and safe-unload status.
`stream360/frame` accepts `{after}` and returns the latest bounded JPEG frame
as base64 only if its sequence is newer. It uses the same paired POST gate;
frame polling does not affect browser pairing. Only one JPEG frame is held
in memory and it is cleared on disconnect or stop. Raw I420 and audio are not
returned.
`stream360/prepare-unload` sends the vendor `X` control; the console must report
`SAFE_TO_UNLOAD` before `stream360/stop` closes a live connection. These routes
use normal paired browser authorization. The receiver does not launch modules.

Future native clients must use authenticated requests with the expected origin, or a separately designed and reviewed native-client authentication flow. No unrestricted CORS is planned.

## Read-only telemetry

`connect` and `status` now return `temperatures: {cpu, gpu, edram, motherboard}` (finite Celsius numbers or null) and `current_title: {executable, title_id}` (strings or null). Sensor support can be partial. Only these explicitly projected fields leave the bridge; raw COM/JRPC responses are not forwarded. The title ID is an eight-character uppercase hexadecimal application ID, not a console or account identifier. Zero/invalid/out-of-range sensor responses become null. An unsupported telemetry command does not fail the core status request.

The browser polls status every 10 seconds while visible and idle. Last-success age is measured in the browser, so the UI can mark stale data even if the bridge stops responding. No telemetry is saved in browser storage. `nebulah.accent` is the only saved browser preference.

## Explicitly confirmed CPU-key reveal

Both routes use the same pairing-token and same-origin protections as other API operations. `POST /api/cpu-key/prepare` with `{}` returns a `confirmation_ticket` valid for 60 seconds; it performs no console read. After the user confirms, `POST /api/cpu-key/reveal` with `{ "confirmation_ticket": "...", "confirmed": true }` returns `{ "cpu_key": "<32 uppercase hex characters>" }` if supported. Tickets are single-use, expire, and are invalidated on connect. Missing/false/non-boolean consent cannot invoke the adapter. An invalid or unsupported response fails closed with the generic error response; the raw plugin response is never returned. Status remains key-free. Consent is enforced as an API workflow; authenticated custom clients are responsible for presenting their own confirmation UI.

## Build registry

Authenticated `registry/list` returns `builds` plus the catalog content revision. `registry/check` takes `sha256`, integer `size`, and optional `build_id`; returns status, actual digest/size, expected record, matches, discrepancies and catalog revision. This is a caller-supplied digest lookup, not a server byte check, and always returns `eligible_for_install: false`. Neither route needs a console connection.

`validate` accepts optional `build_id` and now returns `size` and `verification` measured from actual console-file bytes. Revoked/mismatched/unknown-selected builds and registry errors get no launch ticket. Launch reloads the catalog to honor revocations and compares the bytes again. Unknown/unreviewed local applications retain manual structural launch behavior; they are not labeled reviewed. The CLI `tools/xex_registry.py verify FILE --build ID` provides the stricter actual-file, reviewed-only preinstall gate. See `registry/README.md` for status semantics and trust limitations.

## Repositories and plugin inventory

Repository routes require an authenticated browser session and same-origin checks. No console is required for repository management.

- `repos/list {}` → preset/saved repositories and last-success snapshots.
- `repos/save {repository}` / `repos/remove {repository}` → save a canonical `owner/repo` or HTTPS GitHub URL, or remove a user-saved entry. Presets remain tracked.
- `repos/check {repository}` → metadata/revision for one saved repository, `first-check`, `changed`, `unchanged` or `unavailable`; `push_changed` is separate from default-branch `revision_changed`. On failure `last_success` is historical, not current. Partial release failures are `release_status: unavailable`.
- `plugins/list {}` → console observation state/items, loaded bundled backend components, and user metadata registrations.
- `plugins/register {name, version, repository}` → save metadata only, `loaded: false`; automatically track its repository.
- `plugins/remove {name}` → remove metadata registration only.

Limits: 50 repository subscriptions and 100 plugin registrations. Storage is host-local SQLite. API checks do not accept arbitrary URLs/hosts or fetch executable artifacts. A revision change is independent of reviewed-build hash verification and does not approve installation.

## Game shortcuts

Authenticated, same-origin requests require a connected console. Entries are scoped to the selected target name/IP; blank means the Neighborhood default profile.

- `POST /api/games/list` `{}` returns `shortcuts` with `id`, `name`, `folder`, and `executable`.
- `POST /api/games/save` `{name, folder, executable}` saves or renames the same folder/file shortcut. `executable` is an optional filename within the folder, or an empty string. The bridge verifies the discovered root, browses the folder, and checks file presence.
- `POST /api/games/remove` `{id}` removes only that target's shortcut. No console files are deleted.

These endpoints issue no launch tickets. Use the existing `validate` and confirmed `launch` flow.

`POST /api/games/inspect` `{path}` reads a console XEX and returns its filename, plugin flag, game verification report (including allowlisted execution metadata, optional local catalog artwork and reviewed references), and extension capability states. It does not launch, load plugins, or issue a launch ticket. Use one request per file to bound transfers; XEX inspection remains limited to 64 MiB. Trainer and title-update activation/installation and GSC actions are unavailable in the current adapter; unknown API operations are rejected. `validate` also returns `game_verification`, and game mismatch/revocation blocks ticket creation and launch.

For a non-plugin file with complete valid execution metadata, `games/inspect` also returns an opaque `inspection_id` and `candidate_expires_in: 600`. Otherwise it returns `candidate_unavailable` and no proposal ID. IDs reference at most 32 in-memory measurements, expire after 10 minutes (or earlier if evicted), and are cleared on reconnect. They are scoped to the bridge's current console connection and never authorize launch or installation.

`POST /api/games/propose` `{inspection_id, title, provenance}` returns `{candidate}` without modifying either catalog, console files or shortcut storage. It requires the existing pairing-token, same-origin and connected-console checks. Title and provenance must be nonblank strings of at most 1024 characters without control characters, within the normal 4096-byte request limit. All other request fields are rejected; the client cannot override filename, metadata, hash, size, review or trust. Missing/expired/reconnected inspection IDs are rejected; inspect again.

The response is one entry compatible with the game-baseline schema/tooling: deterministic `id`, user-supplied `title`/`provenance`, measured `filename`, `title_id`, `media_id`, `version`, `base_version`, `sha256`, `size`, `state: "candidate"`, and `unmodified: false`. No review object or trust grant is generated. `unmodified: false` means unmodified provenance has not been attested. A measured hash is not review evidence. The API exports the prior inspection snapshot without rereading the console file; it does not claim the bytes are still current. The UI clears its proposal when selecting/reinspecting another file or closing the preview. Launch verification and catalog review remain separate operations.

## Neighborhood diagnostics

Adapter failures return HTTP 502 (504 for the 40-second adapter timeout) with `error` and a `diagnostic` object: `code`, `title`, `stage`, `reason`, `hint`, and optional `architecture` (`x86`/`x64`, otherwise null). Text is generated from a bridge allowlist; raw stderr/stdout and COM exceptions never leave the bridge. Existing pairing/origin checks still precede adapter access. Failed connect attempts clear the selected target and connection authority. No diagnostic request reads private console information.


`POST /api/storage/discover` (paired, connected): refreshes reported console roots
and probes directory accessibility. Returns `drives` and allowlisted `storage`
source/state/checked/unavailable fields. No file writes or root mounts occur.

### Companion workspace (UI 10)

All routes use the existing pairing token, Host and Origin checks. Profiles can
be managed while paired but disconnected. Other routes require a console target.

| Route | Request / result |
|---|---|
| `profiles/list`, `profiles/save`, `profiles/remove` | Named explicit target, optional saved ID; no private identifiers |
| `favorites/list`, `favorites/save`, `favorites/remove` | Console-scoped path/name/directory; list includes recent launches |
| `storage/capacity` | Discovered `root`; returns total/free/used bytes |
| `scan/start` | `path`, `depth` 0–12, `formats` (`xex` default or `iso-god`), optional `view` (`files` default or `installs` for XEX); ISO/GOD requires `disclaimer_accepted: true`; returns opaque scan ID |
| `scan/step`, `scan/cancel` | `id`; one directory per step, counts and state |
| `library/list`, `library/clear` | Per-target saved index; default list returns raw `files`, legacy copy `groups`, physical `items` and optional cached `covers`. `view: "installs"` returns selected `files`, `items`, `inventory_count` and relevant covers. Clear removes local records only |
| `library/prune-uninspected` | Optional discovered `root`; preview returns `count` of local game entries without a successful XEX inspection. Commit requires `confirmed: true` and matching `expected_count`; removes those local records and labels, never console files |
| `metadata/lookup` | 8-hex `title_id`; cache only unless `online: true` |
| `transfer/start` | `direction`, `path`; uploads also require size/SHA-256/confirmed |
| `transfer/chunk` | `id`, exact `offset`; upload includes base64 `content`, download returns it |
| `transfer/finish`, `transfer/cancel` | `id`; upload finish advances one phase per call; only completed transfers return SHA-256 |

Transfer chunks are capped at 64 KiB decoded; only that route accepts JSON bodies
up to 100,000 bytes. Other requests remain capped at 4,096 bytes. Files are capped
at 128 MiB. Upload start requires `upload_protocol: 2`; stale clients are refused.
For uploads, the bridge converts the requested filename to ASCII letters, digits,
underscores and hyphens, preserving a conventional extension. It caps the final
name at 32 characters and returns the actual destination in `path`. The browser
shows any changed name and requires confirmation before staging chunks. Existing
destination checks use that returned path; file bytes and SHA-256 are unchanged.
Upload chunks stage bytes in an OS temporary directory on the bridge PC, with no
console writes. Upload `transfer/finish` advances `phase`: staging → sent (one
SendFile), sent → verified (a separate ReceiveFile session and full SHA-256 check),
verified → finalized (rename after a fresh destination-absence check). Clients
must call finish until `state: completed`, checking cancellation between calls.
Both the staged hash and the read-back hash must match the source hash. Each bulk
send/read-back operation has a 180-second COM timeout and a 210-second parent-process deadline; other adapter operations retain
40 seconds. Local staging is removed on terminal state or reconnect; remote
partials are retained on failure/cancellation. A process crash may leave local
temporary files. Cancellation cannot interrupt a running COM call. No
caller-supplied local filesystem paths or remote arbitrary commands are accepted.
Transfer/scan sessions are in memory and cleared on reconnect. Metadata comes only
from fixed x360db GitHub paths with no redirects; remote artwork URLs are ignored.
Library listing is cache-only and performs no console or Internet reads. Each
file includes `format` (`xex`, `iso`, `god`, or `unknown`) and nullable `inspection`.
An explicit `games/inspect` saves only server-measured size, SHA-256, inspection
time, plugin flag and allowlisted XEX execution metadata. Inspection is historical;
unchanged listed size does not prove unchanged bytes. A rescan with changed size
invalidates the saved inspection. No review status, launch ticket or private
console information is persisted in this index.

Groups include `id`, `name`, `title_id`, `format`, `identity`, `paths` and optional
`cover_title_id`. The optional `covers` object maps Title IDs to cached image data,
without repeating an image for each build. XEX copy groups require matching
filename, nonzero Title ID and Media ID, file/base versions, disc number and disc
count. Plugins and incomplete identities remain separate. ISO/GOD candidates
remain separate paths until bounded format inspection exists. Matching header
identity is not byte equality, completeness, compatibility or executable trust.
Every title launch still requires the existing fresh single-use validation ticket.

### Physical library catalogue (Trial 10)

`items` is the authoritative Games collection, including an empty array. Each item
includes `kind` (`installation`, `plugin`, `iso`, `god`), stable display `id`,
`install_path`, `name`, `name_source`, `format`, selected entry `paths`, `categories`,
`favorite`, `auxiliary_count`, historical `title_id`/`identity` and cover references.
Paths are selected entries, not every file in the package. Install IDs derive from
physical folder paths; they do not establish executable trust or byte equality.
Confirmed plugins remain separate files and never gain a title-launch ticket.

`library/list {view: "installs"}` omits raw copy groups and auxiliary file records.
It performs no console or network reads. `scan/start {view: "installs"}` uses XEX
discovery, prefers `default.xex`, skips support/backup paths and stops descending
into identified package folders except named discs. Root dashboards and collection
folders do not block child installs. `view: "files"` retains advanced raw discovery.

A sole saved nonstandard XEX can supply a launcher. Ambiguous folders require an
explicit name, category, mode or favorite via existing `library/label`. Explicit
alternates share their physical install card; explicit labels can include paths
excluded by automatic conventions. Plugin flags always take precedence. No schema
migration, console deletion, private-information read or trust promotion is involved.
See [Games workspace](docs/GAMES_WORKSPACE.md) for policy and acceptance limits.

`status` may include `launch_tracking` with accepted/confirmed-path/
confirmed-title-id/unconfirmed and elapsed seconds.

Downloads also allocate a local staging directory. The first `transfer/chunk`
receives the complete console file once (210-second adapter deadline), validates
its size, then serves chunks from that copy. Browser chunk/finish request timeouts
are 240 seconds. Download chunks no longer invoke COM ReadFileBytes. Final SHA-256
is computed over the bytes served; the browser checks its own hash before saving.



### Recovery hold (Trial 7, hardware failure acceptance pending)

Bulk send/receive/verify/finalize adapter errors, status failures and forced
adapter timeouts latch an in-memory bridge-wide recovery hold. Transfer-phase
adapter failures also hold access. Subsequent console routes return HTTP 423 /
RECOVERY_REQUIRED without starting PowerShell. A status failure may expose one
explicitly confirmed warm reboot; the server consumes that allowance before
calling Neighborhood. This includes other paired pages and session/resume.
Browser logout remains local; paired sessions have no idle deadline.

- `recovery/status` takes `{}` and returns `recovery_required`, `warm_reboot_available`
  and the first safe diagnostic, without querying the console.
- `transfer/status` takes `id` and reads existing in-memory transfer evidence.
- `transfer/cancel` is local cleanup; it preserves failed/completed terminal states.
- `connect` requires `recovery_confirmed: true` while held. A successful explicit
  status probe clears the hold and invalidates the old transfer. A failed probe
  retains the original hold and transfer evidence. No automatic transfer retry.

Transfer failures return safe structured `diagnostic` fields (including phase and
staged/streamed offset) plus `recovery_required`. Offset is NOT a measurement of
bytes sent by SendFile. Upload phase can report sending/verifying/finalizing on
failure. `remote_partial_possible` means sending was attempted, not that a file
was observed. A failed rename leaves the destination outcome uncertain.

The HTTP server remains single-threaded. Browser transfer requests allow 300
seconds. Pairing has no activity polling. Synchronous COM calls can still block
other requests; do not replace this with an unguarded threaded server.

## Startup pairing (Trial 8)

`session/local-pair {}` issues a waiting browser session only to a request originating
from the bridge PC itself, with exact Host/Origin checks and an empty JSON body.
It needs no token and performs no console call. Other LAN clients cannot use it;
phones pair through their six-digit PIN. `session/pair {}` remains a PC-local
startup handoff using a Bearer credential, with
exact Host/Origin checks. The handoff is single-use, expires after 120 seconds,
and is removed from the browser URL before exchange. It returns
`{ "awaiting_console": true }` and an HttpOnly, SameSite=Strict session cookie;
it performs no console operation and does not return the bridge token.

Pending sessions authorize only `connect`, `session/resume` and `session/logout`.
Resume returns `awaiting_console` without querying a console. Waiting
authorization is retained until connection, logout or bridge restart. Active
browser cookies persist across browser restarts. On a normal LAN bridge
shutdown, only SHA-256 hashes of active cookie values and of the explicit
console target are retained in a local
handoff file for 180 seconds. A restarted bridge accepts the old cookie only
after reconnecting to that same target. Until then, requests return 503 and
the browser retries; a different target or expired handoff requires new pairing.
No console recovery confirmation is automatic. Absent-console attempts remain
serialized.

For LAN phone access, an activated PC browser session can call
`session/phone-pin {}` from the PC itself while its Neighborhood console is
connected. The server returns the bridge URL and a six-digit PIN generated with
`secrets.randbelow`. Repeating the request returns the same PIN while the bridge
runs. A phone calls `session/phone-pair {"pin":"012345"}`; the bridge reads the
existing console status, issues a separate HttpOnly browser session, and does
not invoke `connect` again. Sessions remain active until sign-out, with the
same-console restart grace described above. The PIN itself does not survive a
bridge restart. Five incorrect PIN attempts from one client IP block it for 15 minutes.
A disconnected console, wrong Origin, loopback hosting and remote PIN creation
are rejected. The terminal pairing token and startup handoff work only from the
PC. Keep the PIN private on a trusted LAN; local HTTP is unencrypted.
The phone still uses the PC's local HTTP
bridge for Neighborhood operations; it never accesses COM directly.

## Failed upload cleanup trial

After a cancelled or failed upload that reached the console, the browser offers
**Remove failed partial**. The request is `transfer/cleanup` with the same
transfer `id`, exact generated `.part` path, `confirmed: true`, and—when a
recovery hold exists—`recovery_confirmed: true`. It can remove only the partial
belonging to that failed upload. It cannot remove download files, active jobs,
final destinations, arbitrary paths, or files from another transfer. Cleanup is
explicit and never automatic.

## Games organization and plugin adapter (Trial 9)

- `scan/start` accepts either the existing `path` or `paths` (1–32 folders under
  discovered roots), never both. Roots are deduplicated case-insensitively. One
  queue shares the 1,000-folder / 2,000-result / 30-minute limits across all roots.
- `library/label` accepts `path`, optional `name` (at most 128 characters),
  `category` (`uncategorized`, `games`, `homebrew`, `emulators`, `apps`, `plugins`, `stealth`), `mode`
  (existing game-mode allowlist) and boolean `favorite`. It requires an existing
  saved record for the active target and rejects extra fields. It makes no console
  call and stores display data only. Known plugins cannot receive launch modes.
- `library/list` includes optional per-file `label` and `last_launch` objects.
  Groups additionally expose `name_source`, `metadata_available`, `categories`
  and `favorite`. Folder hints are not measured title identity. Recent records
  preserve `accepted`, `confirmed-path`, `confirmed-title-id` or `unconfirmed`.
- `plugins/capabilities {}` returns the explicit Neighborhood adapter capabilities.
  `load` requires a live JRPC2 export probe. `unload` remains false in this beta; `slots` and
  `install` stay unavailable. Module names or caller claims cannot enable writes.
- `plugins/library {}` reads saved plugin-flagged observations for the active target.
  It does not query the console, issue tickets or infer currently loaded modules.
- `plugins/forget {path, sha256}` removes one matching saved plugin inspection,
  its local library entry and label. It accepts a formerly discovered root so a
  moved USB file can be cleared. It never deletes the console file or unloads a
  running module; a changed inspection requires a fresh list before removal.
- `plugins/inspect {path, build_id?}` measures actual remote XEX bytes, requires the
  DLL/plugin flag and reports `sha256`, `size`, `review_status`, `discrepancies`,
  and `install_available: false`. A DLL-only XEX is accepted here but remains
  rejected by title-launch inspection. Inspection creates no launch ticket.
- `plugins/load {path, sha256, confirmed: true, build_id?}` rereads actual console
  bytes, requires the DLL/plugin flag, a matching submitted SHA-256, discovered
  storage root, and a live JRPC2 probe. Revoked, mismatched and unavailable
  registry results fail closed. Unknown bytes are reported as unknown, not trusted.
  The dedicated module adapter calls `XexLoadImage` and confirms the module name
  appears in the loaded-module inventory. For a selected `Usb0:` path it may use
  the console's `Usb:` alias only after matching that alias's full bytes and size
  to the newly inspected file. The result includes `runtime_path` and
  `path_mode` (`selected-path` or `verified-usb-alias`). It does not use title launch.
- `plugins/unload {name, confirmed: true}` is paused for the public beta and rejects before console I/O. The retained experimental adapter permits only modules loaded during the
  current Nebulah bridge connection, except `Xbox360Stream.xex`, which also
  requires the current receiver's `SAFE_TO_UNLOAD` signal and matching console IP.
  The adapter calls `XexUnloadImage` and confirms the name disappears. It does
  not alter the module load count in console memory. A still-loaded module is
  reported as failure.
- `plugins/install` and `plugins/slots` remain unavailable in the runtime adapter. DashLaunch boot slots use the separate `console/launch-ini/plugins/*` routes above.

All existing authorization, single-threaded dispatch, recovery-hold and title-launch
invariants still apply. See [Games workspace](docs/GAMES_WORKSPACE.md) for browser
batch limits, data migration and hardware acceptance.

## Component scope and executable upload checkpoint (Trial 13)

`library/list {view: "installs", root?}` returns physical cards and selected records
inside Games, Plugins, Homebrew, Apps and Emulators immediately under storage roots,
plus recognized components elsewhere. Unknown outside-folder XEXs remain excluded.
Optional `root` must be an exact discovered root, matched case-insensitively; it
restricts records, items and covers to that device. It is also supported on the
ordinary inventory view. Listing remains a saved-data read without console calls.

Trial 13 suppresses duplicate physical `items` for the same recognized component
and XEX filename, case-insensitively. Available `Hdd:\` paths win, then shallower
and alphabetical paths. Different filename variants stay distinct; name-based
preference grants no trust or byte-identity claim. Game installations with matching
saved, structurally non-plugin launcher SHA-256 and listed size display once.
Title ID, names and equal sizes alone never collapse game copies. Uninspected or
size-invalidated copies remain distinct. Root filtering precedes suppression.
`view: "installs"` transmits only preferred entries; the ordinary view retains all
raw `files` and legacy `groups` while its physical `items` follow this policy.
The preferred item's labels and launch entries are retained. No console or database
records are deleted, and fresh inspection/ticket requirements remain unchanged.

`games/addons {path}` is a read-only lookup for a selected saved game XEX. The
bridge derives Title ID from a saved measured XEX inspection, never from the
request. It checks that game's Mods, Mod Menus, Trainers and Title Updates folders;
known Aurora `User/Trainers/{TitleID}` folders; discovered roots' shared
`Content/0000000000000000/{TitleID}/000B0000` folders; and `JTAG/{TitleID}`.
The response contains bounded `trainers`, `title_updates`, `mods` and `mod_menus`
file candidates, `title_id`, `folders_checked` and `incomplete`. At most 48 folders
and 120 files are considered. A missing Title ID limits discovery to the game's
own folder. The request performs directory listings only. The Games card offers
an explicit **Find installed content** action and first calls `games/inspect` if
the selected launcher has no saved Title ID. That separate call reads the XEX
through the existing 64 MiB inspection limit. Neither action launches, loads,
installs or activates found files. Aurora's active TU state is unavailable here.

### Storage and content previews (Trial 15)

`storage/health {}` probes each currently discovered root and reports `available`,
`unreadable` or `unavailable` for roots with saved library records. It retains
records for missing storage. `matching_xex` groups saved XEX paths only when their
measured SHA-256 and recorded size match. It reads no file bytes and deletes nothing;
matching launcher bytes do not establish identical whole-game content.

`games/title-update {game_path, path}` accepts only a title-update candidate found
by `games/addons` for a saved game. It reads at most 128 MiB through Neighborhood,
checks a STFS `CON `, `LIVE` or `PIRS` header with content type `000B0000`, and
returns the package's SHA-256, Title ID, Media ID, version, base version, bounded
header `display_name`/`title_name` when present, and a comparison with saved game
metadata. Header names are untrusted display text. This is structural reading, not signature
verification, active-update detection or compatibility proof.

`games/install-plan {game_path, kind, name, size}` accepts a saved game XEX,
`mods`, `mod_menus` or `trainers`, and a browser-selected local file name/size.
It returns an exact path beneath the game's corresponding folder, whether that
folder exists, case-insensitive name conflict, and reported free-space assessment.
No local bytes are sent or inspected. No folder is created and no install or
activation occurs. Filename, size and capacity must be rechecked before any
future transfer; this preview is not an upload authorization.

`scan/start {view: "installs"}` accepts folders under discovered roots. Directory
traversal can find recognized outside-folder apps/services, while unknown games
and custom apps remain restricted to the five collection folders. Known app
packages stop child/helper traversal; support folders and shared scan limits
remain unchanged. Selecting a device in Games starts a bounded scan and calls
root-scoped listing without executable reads or online lookup. All reloads the
combined saved collection. Device changes serialize jobs, discard old responses
and cancel superseded scans between operations.

Items can have `kind: "plugin"` or `"stealth"`, `plugin_confirmed`, and a `component`
hint with ID, display name, category, basis, source links, observed-hash match and
`reviewed: false`. Stealth's stored category is `stealth`; its display label is
**Stealth Server**. Classification hints do not establish trust or loaded state.
Known plugin/stealth names block `validate` tickets even without a measured DLL flag;
the response includes `launch_block_reason`. Launch rechecks component classification.

Upload protocol 2 retains PC staging and accepts optional `build_id`. After staging
an executable, the first `transfer/finish {id}` returns `phase: "checked"`, a staged
actual-byte `checkpoint`, opaque `consent` and `consent_expires_in`. No upload-file
operation runs. Detection uses `.xex`/`.dll` names or `XEX2` magic regardless of name.
Inspection is limited to 64 MiB and both review catalogues fail closed.

`transfer/approve {id, consent, confirmed: true}` consumes that job's token, valid
for 120 seconds, and returns `phase: "approved"`. This endpoint itself sends no
bytes. Unknown/candidate manual uploads remain unreviewed storage actions; selected
mismatches, unknown selected IDs and revocations cannot be overridden. A subsequent
finish rehashes staged bytes and checks current catalogues before upload. Remaining
finish requests perform full read-back and no-overwrite rename, with another
catalogue/byte check before rename. A changed catalogue requires staging and
confirmation again. Cancellation/reconnect/restart invalidate the confirmation.

Calling finish while checked without approval fails and removes host staging.
Ordinary uploads retain their existing finish phases and 128 MiB limit. These
routes authorize neither executable launch nor runtime plugin loading. The reviewed
repository install gate remains stricter and unchanged. See
[Component catalogue](docs/COMPONENT_CATALOG.md) for measured-hash provenance and limits.

## Optional desktop presence, discovery and RTE edits

`discord/status`, `discord/start {client_id,image_key}` and `discord/stop` are paired-PC-only routes. The bridge sends an opt-in activity through the local Discord desktop IPC pipe. Status contains only enabled/state/image key; no Discord user data, console path or secret is returned. The public application ID is `1557343557046640750` by default in the browser. The `nebulah_n` image asset must exist in that Discord application.

`discover/status`, `discover/filters`, `discover/search {query,genre,theme,mode,year_from,year_to,rating,offset}` and `discover/detail {id}` proxy IGDB metadata through the local bridge. `NEBULAH_IGDB_CLIENT_ID` and `NEBULAH_IGDB_CLIENT_SECRET` are read from its process environment; neither token nor secret is returned. Search is limited to Xbox 360 platform 12, main/remake/remaster/expanded/port game types and 20 results per page. No download action is part of this API.

`rte/poke-preview {title_id,module_base,address,expected,replacement}` is paused in the public beta. Its retained experimental implementation reads and compares exactly four bytes in the running XEX module, then issues a 60-second single-use ticket. `rte/poke-apply {ticket,confirmed:true}` consumes the ticket, rechecks the title/module/current bytes, sends one XBDM `setmem` and reads back to verify. Ambiguous outcomes are reported as uncertain; the client must read again before another attempt. Memory bytes and edit requests are not written to terminal status or the saved library.

`usb/inventory {}` returns an allowlisted, read-only Windows `Get-Disk`/`Get-Volume` snapshot for disks whose bus type is USB. It returns disk number/model/size/status and mounted volume letter/label/filesystem/capacity/health; serial fields are excluded. No disk mutation route exists.

