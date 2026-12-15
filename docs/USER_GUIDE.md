# Nebulah Link — detailed user guide

[Back to the README](../README.md). Detailed instructions for the local UI 16 user-testing build of Nebulah Web App. A locally hosted, responsive browser UI with a Windows Neighborhood bridge. PC and phone browsers use the same API; the console connection stays on the Windows host.

**Hardware status:** the user confirmed live console information, folder browsing and application launching work on their console. Other console configurations still require verification. Production assets contain no demo mode or simulated console data. No proprietary SDK files are bundled.

## Start on Windows

1. Install Python 3.10 or newer and your existing Xbox 360 Neighborhood installation. Confirm Neighborhood can browse the console first.
2. Download this repository with **Code → Download ZIP** and extract it, or clone it.
3. Double-click `Start Nebulah Link.cmd`.
4. Open `http://127.0.0.1:8765` in your browser.
5. The PC browser pairs with its local bridge automatically. Click **Connect console** and optionally enter the console's local IP or Neighborhood name. Blank uses Neighborhood's default. A bridge token is available under **Manual PC pairing fallback** only if local pairing fails.
6. Open **File transfer**. Console storage appears first: select a discovered root, browse to an XEX, inspect it, then confirm launch. File browsers show folders first, then files, alphabetically within each group regardless of capitalization.

The main navigation shows Overview, Games, File transfer, Console, Plugins, RTE / RTM, Live game editing, and Live viewer. **More tools** contains Repositories, Companion tools, and Activity. On a phone, open **Menu** to reach navigation and Phone PIN controls. Overview keeps live readings visible and has an **Open games** shortcut; console details, alerts, favorites, and private-information controls expand only when needed. Games places folder depth beside storage selection and unread-game actions beside **Refresh library**.

The bridge defaults to 32-bit Windows PowerShell for XDevkit COM. If your COM registration uses another architecture, pass the appropriate executable:

```powershell
py -3 bridge/server.py --powershell C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe
```

## Game folder shortcuts

Open **Games** in the sidebar, select a discovered storage root, and browse to a game folder. Enter a shortcut name and save. To enable **Validate & launch**, choose **Use launch file** beside an XEX before saving. A folder-only shortcut opens that folder for browsing.

Shortcuts persist in `.local/games.sqlite3` on the Windows bridge and are shared by paired browsers and phones. They are grouped by the connected Neighborhood console name/IP (case-insensitive). Automatic connection uses Neighborhood's default console. To connect elsewhere, select a saved profile or enter a console name/IP in the connection dialog. Older shortcuts saved under the blank default target remain on disk but are not automatically assigned to a newly resolved console.

Saving confirms the folder is accessible and any selected XEX exists. Every launch still inspects the current file, applies registry checks, requires confirmation, and rechecks the file before execution. Removing a shortcut only removes its saved entry. Shortcut support has automated coverage but still needs a real-console smoke test.

### Game preview and file checks

Choose **Game preview** on a shortcut for an artwork/detail panel and individual XEX launch files. The selected launch file is read automatically; use **Read metadata & verify** for other files such as `default_mp.xex`. Title ID, Media ID, file version and disc metadata come from the XEX. Game names and optional cover art come from the local game catalog; missing artwork gets a placeholder. This is a game-details preview, not a live console video stream.

- **Green check:** exact match to a reviewed unmodified game baseline.
- **Red check:** mismatch against matching reviewed baselines or a revoked file; launch is blocked.
- **Gray question mark:** not checked, unavailable, or no reviewed baseline for this file/edition/version.

Checks are per-file snapshots with timestamps; launching reads the file again. The game catalog starts empty, so real files will initially show unknown. See [game baseline review instructions](../registry/README.md#game-baselines-and-artwork) to propose measured references and optional artwork. A modified file is not automatically malicious, and a green check is not a general safety guarantee.

### Propose a game baseline from the console

1. Open **Game preview** and use **Read metadata & verify** on the XEX you want to propose (the shortcut's selected launch file is inspected automatically).
2. Under **Propose a baseline**, check the selected filename, size and SHA-256. Enter the **Game title** and **Provenance**, describing its source, edition and any known modifications. These are your claims, not inferred review evidence.
3. Choose **Generate candidate JSON**, then **Copy JSON** or **Download JSON**. If clipboard access is unavailable, copy the selected JSON manually or download it.

The export contains one game-baseline entry with the inspected filename, Title ID, Media ID, raw version/base version, SHA-256 and size. It always has `state: "candidate"` and `unmodified: false`, with no review evidence or trust grant. Here `false` means unmodified provenance has not been attested; it is not a finding that the file was modified. The existing check color and `registry/games.json` remain unchanged. Submit the entry through the [separate baseline review process](../registry/README.md#game-baselines-and-artwork); only a separately reviewed exact match can turn green.

Proposals use a bridge-held snapshot of the actual inspected bytes, valid for 10 minutes and cleared on reconnect. Up to 32 recent snapshots are kept in memory; older ones may expire earlier. Reinspect if the file changes or the snapshot expires. Unknown catalog files can be proposed when their execution metadata is complete; malformed XEX files, missing metadata and plugin modules cannot. Exporting reads no private console fields, issues no launch ticket and performs no console/catalog write. Browser/API tests use synthetic files; Windows/console smoke testing remains pending.

**Installed trainers, title updates and mods:** open a game's **Trainers, title updates & mods** section, then choose **Find installed content**. The bridge checks the game's own folders and Title ID paths on discovered storage. If the launcher has not been inspected, this action reads its XEX to obtain the Title ID. Results show file names, sizes and paths grouped as Trainers, Title updates, Mods and Mod menus. An empty group means no matching file was found in the checked locations; an incomplete scan is marked. The active Aurora title update and each file's compatibility remain unknown. The current Neighborhood adapter cannot activate trainers or title updates, install mod menus or inject GSC. Automatic Aurora metadata/artwork import is still pending.

## Open on your phone

On the bridge PC, double-click `Start Nebulah Link.cmd`. New installs enable phone access by default; existing saved choices remain in effect. The launcher selects a private address on an active physical
Wi-Fi/Ethernet adapter and prints the phone URL. If multiple routed adapters are
equally suitable, choose the one on the phone's network. Keep that terminal open.
Connect the PC browser to the console. In the navigation, choose **Show Phone
PIN**. Open the printed LAN URL on the phone and choose **Enter Phone PIN** in
its navigation. Enter the six-digit code shown on the PC. The phone joins the
current Neighborhood connection without entering the bridge token. The PIN is
reusable while the bridge runs. Each paired browser stays active until sign-out
or bridge shutdown. Keep the PIN private; five incorrect attempts from one
device block more attempts for 15 minutes.

If the page does not open, check the URL first in the PC browser. Then right-click
`Allow Phone Through Firewall.cmd` and choose **Run as administrator** to add a Private-profile,
local-subnet-only firewall rule. Confirm the PC network profile is Private and
the phone is on the same network, not an isolated guest network. If the PC IP or
port changes, rerun the firewall helper with the current address/port. The
default port is 8765. Manual address selection remains available:

```powershell
& '.\Start Nebulah Link.cmd' --host 192.168.1.50
```

Replace the example with the PC address shown by `ipconfig`. If the page opens on
the phone but pairing fails, check the PIN on the connected PC. No PC or
console address is hard-coded in the launcher.

LAN mode serves the PC at `http://127.0.0.1:8765/` and phones at the selected private PC address, using the same bridge and console. Open the loopback URL on the PC. LAN pairing and traffic use unencrypted HTTP. Use only trusted private networks; do not expose or port-forward the bridge. HTTPS/reverse-proxy support is future work. The bridge binds the selected LAN interface and loopback, never a wildcard address.

## Included

- Responsive overview, console connection, storage browser, XEX inspection and confirmed application launch.
- Games and homebrew use their console-provided paths; storage roots are discovered via Neighborhood.
- Core status allowlist: console type, kernel, storage roots, supported temperatures, running executable and title ID. Unknown properties display unavailable.
- In-memory session activity; no persistent telemetry, console secrets, serials, account IDs, DVD keys, or keyvault endpoints. CPU-key access is a separate confirmed operation.
- Pairing token, same-origin requests, Host validation, request bounds, fixed adapter operations, and path validation.
- XEX2 structural checks, SHA-256 file identity, short-lived single-use launch tickets, re-read before launch, and DLL/plugin launch rejection.

Structural validation is **not signature verification**, publisher trust, full loader validation, or a compatibility guarantee. Files over 64 MiB are intentionally rejected by this initial inspector. A small external-write race remains between re-read and console launch; avoid simultaneous console file transfers during launch.

## Appearance and live overview

Use **Appearance** in the header to change the accent with the color wheel, brightness slider, RGB channels (0–255), or 3/6-digit HEX. The controls stay synchronized, preview immediately, and remember the chosen color in this browser. Reset restores Nebulah green. Button/card text automatically uses black or white for contrast; dark accents use a lighter related color for text on dark panels. Keyboard users can adjust hue with left/right, saturation with up/down, and brightness with its slider.

The overview includes CPU, GPU, eDRAM and motherboard temperatures, running executable, title ID, connection, console type, kernel and discovered root count. A sticky status bar keeps current title, CPU/GPU and update age visible across sections. Status is refreshed every 10 seconds while visible and idle; hidden tabs, open dialogs and active operations pause polling. Failed refreshes clear readings, and readings older than 30 seconds are labeled stale. Polling preserves the directory being browsed.

Temperature readings and title ID use **optional read-only JRPC v2 `consolefeatures`** commands through Neighborhood. A compatible console plugin must already be installed; this app does not install or load it. Unsupported sensors are unavailable, never zero or invented. The running executable uses Neighborhood's `RunningProcessInfo.ProgramName`; friendly game-name lookup is not implemented. The four accepted sensor values are finite numbers above 0 and no higher than 125 °C; outside-range responses display unavailable rather than a false reading.

Live telemetry was confirmed on the maintainer’s console; other Windows/console configurations still need verification. Automated tests cover response projection and invalid readings, not hardware compatibility. Protocol reference: [JRPC client](https://github.com/XboxChef/JRPC/blob/master/JRPC_Client/JRPC.cs), fixed read operations 15 (temperatures) and 16 (title ID). Normal status polling issues no private-info commands.

## RTE / RTM live title inspector

Open **RTE / RTM** while a game runs and press **Refresh title**. The page shows the current Title ID and the unique matching XEX module. **Use module start** fills a valid address; select 4, 8, 16 or 32 bytes and press **Read memory**. Optional watch rereads that address every 10 seconds while the page is visible. Changing titles, disconnecting or leaving the page stops the watch and clears the result.

Expand **On-disk XEX build** and press **Measure XEX file** to hash the process-reported XEX through Neighborhood. A direct file path must be on a discovered storage root; a device path is resolved only after a live DashLaunch 3.21 check and a matching discovered root. The file Title ID and running title must match before and after inspection. The report shows SHA-256, size, Media ID and XEX versions. It identifies the on-disk file only; loaded code and the active title update remain unverified. The report clears when the running title changes.

## Live game editing

Open **Live game editing** while COD4 is running. **Check live title** confirms its reported Title ID and unique XEX module through the read-only RTE route. **Measure XEX file** then measures the process-reported on-disk candidate. Game mode is shown as not reported because Neighborhood does not expose its active value. **Open screen capture** opens the existing Console still-frame tool for visual checks; it does not verify stats, unlocks or persistence. Rank, prestige, class-name, unlock and mode writes are not offered until a reviewed build-specific recipe and reversible hardware trial exist.

When COD4 Title ID `415607E6` is running, **Check COD4 module** reads four bytes from its active mapped module start. An `MZ` result confirms that mapped-image header was read, not the game build or any mod offset. The bridge checks the title, executable path and module before and after each read. Bytes are displayed in the browser only, without activity logging or local storage. Four-byte editing is paused for this beta until a live console write trial passes. The gated backend issues a 60-second, single-use rollback ticket only after a verified write; host tests do not prove console rollback.

Under **Console**, **Capture screen** requests one XBDM still frame. The browser holds the image until disconnect; the bridge saves no screenshot. The frame can contain whatever the Xbox displays, including overlays. Check JRPC2 also requests a capture after its toast command is accepted. A captured frame helps verify display, but command acceptance alone does not prove a toast appeared.

The **Controller input** buttons in the same panel send one 160 ms press to user 0 through Companion protocol v4. Build and load the optional Companion manager as described below, then select **Check support**. The browser captures a frame after each accepted press; inspect it to confirm the game or dashboard responded. A virtual press without a physical pad has been verified on Dash on one console. Black Ops II did not change selection in the first no-pad trial, so game support remains unverified. Each pulse now releases its temporary XAM hook and virtual binding before returning; the manager still blocks explicit stop/unload while a pulse is active.

After a successful connection, the bridge sends **Nebulah Link connected** as an Xbox toast when JRPC telemetry responds and the notification adapter finds JRPC2. If notification support is unavailable or its reply is unconfirmed, the console remains connected. The `connection_toast` response reports `accepted`, `unconfirmed` or `unavailable`; acceptance does not prove the overlay was visible.

## Plugin and RTE boundary

Plugins cannot be treated as ordinary title launches. A separate JRPC2 adapter permits
explicit module loading only when its live capability probe passes. Direct Neighborhood
unload is paused after an accepted call left the module listed. The adapter inspects
current bytes and checks the module inventory before loading; a successful structure
check does not prove compatibility.

The optional Nebulah Companion XEX manager can load and unload modules it owns. Build
it with `./console_component/build.ps1 -RxdkRoot "C:\Program Files\RXDK-360"`
using a licensed toolchain, then upload and inspect the output from
`.local/console-component/`. No console binary or boot-slot change is bundled. Load
the inspected manager through Neighborhood before selecting its route in Plugins.
The manager tracks up to 32 modules. It reports unload success only after the module
leaves live inventory. A one-shot force release appears only after a failed managed
unload; it can freeze the console and has not passed a failed-unload hardware trial.
Nebulah removes its byte-verified temporary manager copy after a dashboard-ready
reconnect confirms that copy is no longer loaded. Original plugin files are untouched.

DashLaunch slots remain read-only in this beta; preview/save and RTE memory-write
routes reject before console I/O. No arbitrary command endpoint is exposed.

## Architecture

```text
PC / phone browser → local Python HTTP API → Windows PowerShell → XDevkit COM → console
```

`dist/` contains dependency-free browser assets; `bridge/server.py` implements auth, routing, validation and adapter boundaries; `bridge/neighborhood.ps1` contains the Neighborhood COM integration. This separation allows a future native mobile client to reuse the local API. The mobile app will still need the PC bridge unless a separate console-side LAN service is implemented.

See [API.md](../API.md), [ROADMAP.md](../ROADMAP.md), and [AGENTS.md](../AGENTS.md).

## Tests

```sh
python -m unittest discover -s tests -v
node --check dist/app.js
node --check dist/theme.js
node --check dist/companion.js
node --test tests/*.test.cjs
```

Node is only needed for JavaScript syntax checks and tests, not to run the app. Candidate UI tests use a dependency-free DOM harness; they do not establish real-browser or console compatibility. No npm install or third-party Python package is required.

## Console smoke-test checklist

- Confirm XDevkit COM creation in the chosen PowerShell architecture.
- Connect with both default Neighborhood target and explicit target.
- Verify discovered roots and directory entry shapes against actual COM responses.
- Verify available type/kernel fields; unsupported fields must stay unavailable.
- Inspect a known working homebrew XEX; verify hash against a local copy.
- Launch that homebrew after saving the current title's progress.
- Check malformed XEX and DLL modules cannot launch.
- Test a phone on the same trusted network, stale tickets, disconnected console and changed files.
- From Game preview, export an unknown game XEX candidate, compare its fields/hash/size to the inspected file, and confirm copy/download work on PC and phone. Verify it remains gray/unknown and the catalog is unchanged; reconnect and confirm a fresh inspection is required.

This is the user-designated public Web App repository. UI 10 is available for community testing; broader stability is not established until hardware acceptance passes. Nebulah Dash is a separate project and release channel.

Protocol/architecture references: [XboxChef/XDCKIT](https://github.com/XboxChef/XDCKIT) and [Experiment5X/XBDM](https://github.com/Experiment5X/XBDM). These are reference implementations, not vendored dependencies. COM member compatibility remains a hardware validation item.

## Optional CPU-key display

On Overview, choose **Reveal CPU key…**, then **Confirm — read and display CPU key**. Opening the prompt does not read the key. Canceling sends no key-read command. The bridge requires a fresh 60-second single-use confirmation ticket and `confirmed: true` before invoking JRPC v2 type 10. Reconnecting invalidates pending confirmations. This requires compatible JRPC support and remains subject to hardware testing.

The key is shown only in the dedicated dialog. It is cleared after 60 seconds, on dialog close, tab hiding, navigation or connection changes. A late response after dismissal is discarded. It is never included in status polling, activity logs, localStorage, exports or automatic clipboard operations. Responses use `Cache-Control: no-store`; the bridge does not persist keys. This is transient handling, not a guarantee of secure erasure from process/browser memory. LAN HTTP remains unencrypted, which is stated in the confirmation prompt.

## Reviewed-build verification

XEX inspection now reports registry identity separately from structural validity. Select an expected project build to see discrepancies; revoked or mismatched builds cannot launch. The catalog starts empty, so no existing binary is falsely labeled reviewed. Maintainers can propose actual-file hashes with `tools/xex_registry.py propose`, record review/hardware evidence, and revoke entries. `tools/xex_registry.py verify FILE --build ID` checks staged downloads and exits nonzero unless the selected reviewed build matches exactly. Repository installation automation is not yet implemented. See [registry documentation](../registry/README.md) for the workflow and limitations.

## Repository update checks and plugin inventory

Check all preset and user-saved repositories:

```powershell
py -3 tools/nebulah.py check-updates
py -3 tools/nebulah.py save-repo owner/project
py -3 tools/nebulah.py repos
py -3 tools/nebulah.py remove-repo owner/project
```

The presets are `Nebulah360/Nebulah-Web-App` and `Nebulah360/Nebulah-Dash`. The web **Repositories** page offers the same save/remove/check controls. It can pair with the local bridge without connecting a console. Results include owner, stars, last repository push, metadata modification time, default branch, full commit revision, commit date, latest stable release/tag/date, license, forks, issues, archived state and description. First check establishes a baseline; subsequent checks show default-branch revision changes and whether the repository push timestamp changed. This is not a comparison against an installed binary, and a changed SHA can be a rewrite/rollback, not necessarily a newer release.

Only public GitHub REST metadata is currently supported. Private/inaccessible repositories, API limits and network errors are reported as unavailable; previous successful results are explicitly historical. The CLI exits 2 if any repository check is unavailable. Latest release lookup can fail independently of the commit check. No downloads, installs, XEX execution, or registry trust changes occur. Repository owner/stars are informational, not proof of safety.

Local repository subscriptions, last-success snapshots and plugin registrations are stored in `.local/repositories.sqlite3` (excluded from Git). No console secrets or pairing tokens are stored there. The web UI checks one repo at a time; CLI uses up to four workers. API redirects are disabled; only fixed `api.github.com/repos/…` paths are requested. A saved plugin's repository is automatically tracked.

```powershell
py -3 tools/nebulah.py register-plugin "My plugin" --version "1.0" --repo owner/plugin
py -3 tools/nebulah.py plugins
py -3 tools/nebulah.py remove-plugin "My plugin"
# For live backend/console inventory, set NEBULAH_BRIDGE_TOKEN to the token
# printed by your bridge, then use its exact local URL:
py -3 tools/nebulah.py plugins --bridge http://127.0.0.1:8765
```

The web **Plugins** view shows inspected files first. **Inspect another console XEX**, **Module support**, **Module inventory**, and **Track a plugin repository** expand on demand. Module inventory has three compact groups:

- **Console:** module names observed through Neighborhood's `DebugTarget.Modules`. This can include titles/system modules, so plugin classification is explicitly unverified. It is not a complete DashLaunch-slot inventory. Unreachable/unsupported consoles show unavailable. Hardware validation is still required.
- **Bridge components:** bundled Python components actually imported by the running bridge. These are components, not third-party plugins; upstream repository revision is not claimed as their installed revision.
- **Registrations:** names, declared versions and repositories registered by the user. These are saved metadata, not loaded modules. No arbitrary plugin code is executed.

Use Check updates to fill in owner/stars/revision/date metadata for linked repositories. Console module-to-repository mapping is not guessed from filenames. Registrations can be removed without deleting files or unloading console modules.

## Connection error popup

Failed connection attempts show the failed step, an error code, detected PowerShell architecture when available, and next checks. **Copy diagnostic** copies this report; on LAN HTTP where clipboard permission is unavailable it selects the text for manual copying. The report excludes raw COM/process output, console identifiers, keys and pairing tokens. Repeated identical polling failures do not reopen a dismissed popup; an explicit connection attempt can show it again.

The adapter distinguishes PowerShell startup/policy failures, XDevkit COM activation, reading an empty or inaccessible default-console setting, opening the console, drive enumeration, and timeouts. A default console visible in Neighborhood does not identify which of those steps failed in the bridge. Try the console IP explicitly to isolate default-console lookup, and run the bridge under the same Windows account as Neighborhood. Missing optional telemetry remains an unavailable reading rather than a connection failure.

The bridge starts its checked-in adapter with **process-only** `-ExecutionPolicy Bypass`; it does not change the machine/user execution policy or override Group Policy. COM activation tries the existing ProgID, then the registered XboxManager CLSID used by [Source360's connection implementation](https://github.com/CRACKbomber/Source360/blob/master/Source360.Developer/RTE/RTE.cs). This uses your installed COM component and bundles no SDK binaries. Connection works on the maintainer’s tested setup; other architecture/console combinations still require Windows hardware testing.

After extracting a newer beta and copying `.local`, stop the old bridge with **Ctrl+C**, start the new folder with your previous host/port arguments, then hard-refresh the browser (**Ctrl+F5**). Old running processes and cached pages cannot display the new diagnostics.

### Console reading troubleshooting

Open **Console reading details** on the overview to see the source and result for
each reading. See [telemetry mappings and checks](TELEMETRY.md) for the
read-only console tags, protocol references and hardware verification steps.

### Startup adapter settings

The bridge terminal prints its project folder, expected adapter version, versions
read from the local backend/frontend files, COM binding mode, wrapper checksum
prefix and configured PowerShell executable/options before the URL and pairing
token. Mixed, missing or unrecognized files produce an **UPDATE MISMATCH** warning.
This checks local configuration without querying the console; matching versions
do not establish a working COM connection. Update the printed project folder and
restart the bridge, then hard-refresh the browser to load the matching frontend.


## Update an existing Windows installation

Stop the bridge with **Ctrl+C**. Download the newer beta archive, extract it into a
new folder, and copy only your existing `.local` folder into that new folder.
Double-click `Start Nebulah Link.cmd` there and use its printed URL. Keep the old folder until
the new build connects and your saved library appears. The old `update-local.ps1`
command now stops with instructions: it must not download `main.zip` over a beta.

In File transfer or Games, choose **Discover storage** to refresh the console's
root list and check directory access. Only accessible discovered roots enter
that result. Discovery is bounded; partial or inaccessible results are reported.
Use Discover storage again after plugging in a drive or changing titles.

## Companion workspace — UI 10

- **Search & filters:** filter the current File transfer or Games folder by name,
  folders, files or XEX. Folders stay first, each group alphabetized.
- **Breadcrumbs:** click any parent segment above a file listing.
- **Favorites & recents:** favorite folders/files from File transfer; refresh the
  Overview list to reopen them. Recent launches retain the last 30 per target.
  XEX favorites always go through inspection and a new launch ticket.
- **Storage capacity:** Companion tools → Read capacity shows used/free bytes for
  discovered roots. Unsupported drives report unavailable.
- **Launch tracking:** after the existing validated launch, status polling looks
  for a changed running path or Title ID. Title-ID confirmation is labeled
  separately from exact-path confirmation. After 60 seconds without evidence,
  the result is unconfirmed, never automatically retried.
- **Library scanner:** select a folder in File transfer, then start a scan in
  Companion tools. Depth 0–12, at most 1,000 folders / 2,000 XEX results and
  30 minutes. Cancel stops after the current folder. Saved results are an index,
  not a live inventory or approval; rescanning updates entries and Clear saved
  results removes the local index, never console files.
- **Title & cover lookup:** Games automatically looks up eligible titles during
  identification or a game inspection. You can retry from Game preview or enter a
  Title ID in Companion tools. Requests go to the
  [x360db community archive](https://github.com/xenia-manager/x360db); only the
  Title ID is sent. Validated display fields and JPEG covers are cached locally
  (2,000 title names and 200 covers maximum). Artwork eviction preserves title names. Cached artwork can display offline. Metadata never changes
  verification badges, launch permissions or reviewed baselines.
- **Temperature alerts:** enable CPU/GPU thresholds on Overview. In-app alerts
  work on LAN HTTP. Browser notifications require browser permission and a
  supported secure context. Alerts operate only while this page is running,
  rearming when readings drop 3 °C below your threshold. No fan control is changed.
- **DashLaunch launch.ini:** open Console, expand **DashLaunch launch.ini**, then choose **Check active file**. The bridge
  reads DashLaunch 3.21's active-root selector, then lists measured `launch.ini`
  files at discovered storage roots. If the source cannot be verified, no files
  or switch controls appear. **Use now** requests a runtime switch after a fresh
  file hash check; the bridge rereads DashLaunch state before reporting success.
  Existing plugin slots are not reloaded, and the next boot may select another
  root copy. The picker was read-only tested on a live console; switching still
  needs a console trial with a second root copy.
- **Boot plugins:** the same Console panel lists all five configured slots from the verified active `launch.ini`. A module-name observation is separate from a configured path and does not prove loaded bytes. Slot editing and saving are paused in this beta pending a live-console write and reboot trial.
- **File transfers:** download from File transfer → Download from console (full file path), or a File transfer file row. The download picker refreshes discovered roots and opens at the selected root; on phones, scroll the dialog to see all listed files. Upload in the same tab to the selected File transfer folder. Limit 128 MiB per file, 64 KiB chunks;
  the bridge shortens or cleans upload filenames to at most 32 ASCII-safe characters,
  preserving a conventional extension. If the name changes, confirm the exact
  console destination before any bytes are staged. Existing files are never renamed.
  Progress reflects acknowledged
  chunks staged on the PC; sending and verification show indeterminate progress. The complete staged SHA-256 must match the selected
  source before one bulk SendFile operation. A separate adapter invocation reads
  back the complete remote partial and checks its SHA-256 before rename. Existing destination
  names are refused, including a second check before finalizing. Avoid modifying
  the destination from other tools during a transfer. Download bytes are checked
  against the bridge's streamed SHA-256 before the browser offers them for saving.
  Cancellation takes effect after the current staging chunk or console operation; failed/cancelled uploads
  can retain a reported `nb-*.part` file on the console once sending has begun. These files are never launched
  automatically. Reloading/reconnecting abandons the transfer session, not the
  partial remote file. Upload is file transfer, not review, installation approval
  or runtime plugin loading.
- **Console profiles:** save named explicit console names/IPs in the connection
  dialog after pairing. Selecting a profile fills the target; Connect changes
  consoles and clears pending launch/private-consent/scan/transfer sessions.
  Favorites, recents and library records are scoped to that target.

Workspace state lives in `.local/companion.sqlite3`. Pairing tokens and CPU keys
are never stored there. The updater preserves `.local` and verifies `index.html`, `app.js` and
`companion.js` after copying.

### UI 10 acceptance status

Previous console browsing, telemetry and launches were user-confirmed. The new
workspace has host regression coverage; capacity readings are now user-confirmed. Transfer COM operations
still need Windows/Xbox acceptance; an HDD upload failure is under investigation. A full visual browser run was unavailable in
the build environment; DOM interaction tests cover navigation, filtering, alerts,
cancellation and download verification. No simulated console mode is shipped.

On the console, first check profiles/favorites, folder filtering, a shallow scan,
and capacity. For transfers, use a disposable folder and a small text file: upload,
download and compare SHA-256; test cancellation and an existing-name refusal before
larger transfers. Confirm path/title-ID tracking with a known working title and
verify metadata lookup leaves file-trust badges unchanged.

### Transfer failure diagnostics

Uploads use protocol 2: stage on the PC, send once to a random partial filename,
read back the entire file in a separate adapter session, compare SHA-256, and
rename only after verification and a fresh destination-absence check. This
replaces the repeated partial-read/write compatibility path after a reported
404,910-byte upload failed during read-back at offset 327,680.

The UI distinguishes staging, sending, verification and finalization. Console
send/read-back COM operations have a 180-second timeout each; the parent process allows 210 seconds for startup and cleanup. Cancellation is checked
between operations and cannot interrupt an in-flight COM call. The local staging
copy is removed on completion, failure, cancellation or reconnect; an abrupt
process termination may leave an OS temporary directory. Remote partials are
retained on failure/cancellation. No automatic retry or overwrite is performed.
Hard-refresh after updating; stale upload clients are refused with an update hint.

Errors identify send, full read-back, hash or rename failures. The terminal prints
allowlisted codes, stage, architecture and HRESULT without file contents or
console identifiers. Keep the partial while investigating and report the phase,
code/HRESULT and file size. The new path has host coverage for the reported file
size. The user confirmed completion of the 404,910-byte HDD upload with SHA-256
`1eb7064fa4fca75a8ac7ef50fdb3674b43a7d751031a4c91c4df909e4d29900c`.
Browser download round-trip confirmation remains pending.

Downloads now use one bounded ReceiveFile operation into an OS temporary file,
then stream that copy to the browser in 64 KiB chunks. The first chunk request
performs the receive, with a 210-second adapter deadline; the browser waits up to
300 seconds. Both the bridge and browser hash the streamed bytes. Local staging
is cleaned up on completion, cancellation, failure or reconnect. This avoids the
chunk-read API that returned access denied at offset zero. Real-console download
confirmation remains pending. Both upload and download controls are in File transfer.


## Games workspace — Trial 14

Open Games and use **Scan for games** to discover and index all accessible storage
without finding each launch path manually. Use **Organize** to save a name, category,
mode and favorite per location. Cards expose **Launch**, which still opens fresh
inspection and explicit confirmation. Each physical install has one card;
auxiliary XEXs stay hidden. Multiple selected launch entries require choosing a path.
Use **Choose another launch file** to include a custom app or alternate explicitly.
The Games scan and bulk identification read selected launchers; raw file discovery
remains available through Companion tools.
The Plugins page reuses the File transfer console browser: choose **Browse console files**,
select a discovered storage root, open folders, and choose an XEX. Selection fills the
inspection path but does not execute the file. Inspect it before using the separate
capability-gated JRPC2 load control. Module loading does not install plugins into
DashLaunch slots; installation remains unavailable.
Choose all discovered storage or one real root in the Games dropdown. Selecting a device scans and loads only that device, without downloading
executables. Games, Plugins, Homebrew, Apps and Emulators are collection folders;
recognized components can also appear at other locations on that device. Known apps receive friendly category hints; plugin and stealth hints
have no title-launch controls. Known Aurora/DL30/provider files appear at their existing locations.
Unknown outside-folder XEXs and nested helper files stay excluded.
Duplicate known XEX filenames display once, preferring an existing HDD copy.
Matching measured game-launcher SHA-256 and size also display once; choose
**Identify unread games** to measure unread copies. Different or unread bytes stay
separate. Selecting one device shows its own copy. Filtering preserves console
files and saved records, and preferred storage never grants security trust.
Executable uploads show a staged-byte report and require a separate confirmation
before sending. Unknown hashes remain unreviewed.
See [Component catalogue and upload checks](COMPONENT_CATALOG.md) and
[Games workspace](GAMES_WORKSPACE.md) for limits, rollback and acceptance.

