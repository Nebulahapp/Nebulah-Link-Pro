# UI 16 · Trial 18 — release acceptance

## Connected web smoke — October 12, 2026

| Check | Result and evidence |
| --- | --- |
| Release smoke continuation | PASS on the primary PC and this console: 409 Python tests, 169 JavaScript tests, six PowerShell fixtures, and syntax checks for `dist/app.js`, `dist/companion.js`, `dist/session.js`, `dist/theme.js`, and `dist/rte.js`. Chrome Quick Find resolved a saved game by Title ID `415608C3`, name, and its actual `USB0:\Games\Call of Duty 4 Modern Warfare` path; selecting the result opened Games. At 320 px, Overview, Games, File transfer, Console, Plugins, RTE / RTM, Live game editing, Live viewer, and Settings had no page-level horizontal overflow; the desktop viewport was restored. An in-app CPU alert triggered at a temporary 55 °C threshold against a 63 °C reading and cleared after restoring alerts off and both thresholds to 80 °C. A file and folder favorite persisted, duplicate folder save remained one entry, and both new favorites were removed without changing older favorites. `USB0:\Menus\Myten_V1.2.xex` failed title inspection with Launch disabled. A cancelled cold reboot left `dash.xex` running; one confirmed cold reboot disconnected XBDM, passed through `lhelper.xex`, and returned to responsive `dash.xex`. Chrome reconnected through Neighborhood's blank default target, and a browser reload resumed the paired PC session without another sign-in. The active `HDD:\launch.ini` read showed five configured slots; `NebulahCompanion.xex` was configured and its filename observed running. Slot source identity remains unproven. |
| Aurora launch retry and recovery | LIVE PARTIAL: Chrome reinspected `HDD:\Aurora\Aurora.xex` at SHA-256 `583bcd442d8017d6fcb2645b93cda987f4c0a43a688b652d7364ccaedaeefa9f` and launched it through a new single-use ticket. Neighborhood reported the running `\Device\Harddisk0\Partition1\Aurora\Aurora.xex`, Title ID `FFFE07D1`, responsive telemetry, and 11 storage roots. Chrome captured a 1280 × 720 frame. A read-only XBDM listener saw execution transitions and no exception or break event during its 60-second window. Overview readings, browsing `HDD:\Aurora\` (eight entries), the 54-install saved library, loaded Companion view, and the non-COD editing gate responded while Aurora ran. Chrome still marked the launch unconfirmed after 60 seconds; the device path and inspected storage alias did not match, and the inspected XEX returned no execution metadata (`metadata: {}`), so name/Title ID confirmation was unavailable. Return to Dash sent one warm reboot; Neighborhood reported `dash.xex`, and Chrome reconnected with a blank target through the Neighborhood default. The preceding freeze remains intermittent and unexplained. |
| Host regression | PASS: 409 Python tests, 169 JavaScript tests, `node --check dist/app.js`, and all six PowerShell fixture scripts. The transfer fixture initially failed to parse because its source extraction crossed the newer `create-directory` action; its boundary was corrected and the suite rerun. |
| Chrome connection and reads | PASS on the primary PC and console: the normal local launcher opened Chrome, paired automatically, connected to Neighborhood's default console, displayed live temperatures and `dash.xex`, discovered eight storage roots, and browsed 66 HDD entries. Console capture returned a 1280 × 720 frame. Games displayed 54 saved installs; Quick Find returned Black Ops II for Title ID `415608C3`. Settings loaded. Live game editing correctly withheld write controls while Dash was running. |
| Chrome transfer | PASS: a disposable 1,024-byte browser-selected file uploaded to `HDD:\nb-smoke-20261012.bin`, downloaded through Chrome, and matched SHA-256 `785b0751fc2c53dc14a4ce3d800e69ef9ce1009eb327ccf458afe09c242c26c9` on the PC and console. The exact console file was hash-checked, deleted, and confirmed absent. An automatic safety review denied deletion of the two PC fixture copies; they remain at `.local\smoke-20261012\nb-smoke-20261012.bin` and the user's Downloads folder. |
| Aurora launch retest | LIVE FAIL: Chrome inspected `HDD:\Aurora\Aurora.xex` at the previously measured SHA-256 `583bcd442d8017d6fcb2645b93cda987f4c0a43a688b652d7364ccaedaeefa9f` and launched through the single-use ticket. The command was accepted, then the app entered `NB-R01`; XBDM TCP 730 timed out and status had no telemetry or storage after a further wait. The maintainer confirmed the console froze and power cycled it. Neighborhood then reported responsive `dash.xex` and ten storage roots. A bridge restart opened a fresh, automatically paired Chrome tab showing Connected and live temperatures. In-place Chrome recovery confirmation could not be completed through browser control because its JavaScript dialog handler timed out. Neither Aurora title completion nor exact-path confirmation passed. No launch retry or remote power command was sent. |

This is a repeat smoke on the existing setup. It does not close second-PC, second-console, physical-phone, or gated-write acceptance. The successful Aurora retry does not explain or rule out the earlier freeze.

Newest results are first. Older blocked rows below remain as trial history. Historical rows use the launcher names present when those builds were tested. Current files are `Start Nebulah Link.cmd` and `Allow Phone Through Firewall.cmd`.

## Public beta gates and Settings — October 8, 2026

| Check | Result and evidence |
| --- | --- |
| 1. Untested force release | PASS for beta gating: `plugins/force-release` now fails before console I/O, and the advertised capability is false. Direct unload, DashLaunch slot writes, RTE writes and COD edits remain gated. Force release itself has not passed a live hardware trial. |
| 2. Clean extracted launcher | PASS on this existing Windows PC: copied 163 repository files into an isolated folder with no `.local`, `Backup`, test watchdog, or XEX artifacts. `Nebulah-Link.cmd` found Python and Neighborhood, created local preferences, and started the only bridge at port 8766. Chrome paired automatically, reconnected after refresh, discovered ten roots, and browsed 66 HDD entries. `HDD:\Games\Call of Duty Black Ops II\default.xex` was structurally inspected and measured at SHA-256 `3b679d48bfee1d2fdd6fdb826bd30481607c45307fd74aaa949045182ab3b3f4`; the launch command was accepted and the requested Title ID was observed, but the exact executable path was not confirmed. The isolated bridge was stopped and the normal port 8765 bridge restored. A first-run PC lacking Python or Neighborhood still needs a separate Windows trial. |
| Second Windows PC video and follow-up | PARTIAL: the maintainer's October 8 screen recording shows an extracted Nebulah Link folder launching through `Nebulah-Link.cmd`; the launcher found installed Python and Neighborhood, started the local bridge, and opened Chrome with automatic PC pairing. The app initially showed the console offline because Neighborhood's default console used an old IP. An explicit target connected to `dash.xex`, displayed live temperatures, and captured an Xbox dashboard frame. After correcting Neighborhood's default, the maintainer confirmed automatic connection with the target blank. The video does not show file transfer, inspected XEX launch, power recovery, or a first run without Python or Neighborhood. The archive's exact commit and bytes were not visible. |
| 3. Chrome upload | PASS on this PC and console after Chrome extension file-URL access was enabled. Chrome selected a 65,537-byte disposable file and uploaded it to `HDD:\nb-browser-upload-20261008.bin`; console readback and the downloaded Windows copy matched SHA-256 `3123afca912e156e19bcd2055eb92e944cf6e6fdb0eef16d65464342ad1f5a1a`. A same-name upload was refused without overwriting. A separate Chrome upload was canceled before finalizing; the app reported a `.part` file and removed it through its cleanup control. A console listing confirmed both disposable files absent. |
| Missing-prerequisite guidance | PASS for bounded failure handling: the real launcher refused an invalid selected PowerShell/Neighborhood path with NB-B04 before console I/O. In a separate extracted copy, only Python and WinGet lookup results were substituted to exercise NB-B01 (both missing), NB-B02 (installer failed), and NB-B03 (installer exited successfully but Python remained unavailable). Each returned an actionable message and exit 1. All 14 legacy `start-local.cmd` help references now name `Nebulah-Link.cmd`. These fault-injection checks do not prove a real WinGet install or behavior on a PC without Python or Neighborhood. |
| Unified launcher and standalone preview | PASS on the primary PC: new installs enable private-LAN phone hosting through `Nebulah-Link.cmd`; the bridge generates a six-digit PIN at startup and shows it only to a paired PC browser after console connection. The source ZIP has one bridge start command; `allow-phone.cmd` remains a firewall helper. A PyInstaller 6.22.3 one-folder preview launched through `Nebulah-Link.exe` with bundled Python, found Neighborhood, and connected Chrome automatically to `dash.xex`. Its paired PC browser displayed the phone URL and PIN. The standalone preview was not tested on another PC or phone, and its executable is unsigned. |
| Extracted preview archive smoke | PASS on the primary PC and current console: 81 ZIP entries matched the working source by SHA-256 before extraction. The isolated launcher found Python and Neighborhood, started at port 8767, and Chrome paired and connected automatically to Neighborhood's default console. Eight storage roots appeared; HDD browse returned 66 entries. Live temperatures and a 1280 × 720 Xbox frame were read. `HDD:\Aurora\Aurora.xex` passed structural inspection with measured SHA-256 `583bcd442d8017d6fcb2645b93cda987f4c0a43a688b652d7364ccaedaeefa9f` and unknown reviewed-build status. The launch command was accepted and status reported `Aurora.xex`; the exact executable path remained unconfirmed. A warm reboot was accepted, then blank-target reconnect reported `dash.xex`. No console file was written. The final commit archive also passed byte verification and extracted startup smoke below. |
| Aurora launch status and Xbox Live | LIVE ISSUE: Aurora and Dash shared Title ID `FFFE07D1`; Neighborhood reported Aurora through a device path while the inspected file used `HDD:\`, so the launch tracker timed out as unconfirmed despite the changed executable name. The tracker now records a distinct name-and-Title-ID observation without claiming an exact path; host tests pass. The October 12 live retest froze the console; see the newest row above. After the earlier warm reboot, the maintainer reported Xbox Live sign-in error `80004005`, then confirmed the console returned online. The sign-in cause is unknown; local Neighborhood recovery had already passed. No further power command was sent in that earlier trial. |
| Phone continuation | MAINTAINER CONFIRMED: PIN pairing, phone upload/download, and reconnection after a bridge restart work on the real phone. File hashes, session expiry, wrong-target isolation, phone Admin refusal and portrait/landscape layout have not yet been reported for this continuation. |
| Beta archive | PASS on the primary PC for committed-byte identity and extracted startup: the packager uses `git archive` with line-ending conversion disabled. An earlier clean-tree ZIP had 12 text files that differed from Git blobs only by CRLF conversion; that build was retired. Every file in the committed source archive matches its Git object; `.local`, tests, watchdog files and console binaries are absent. The extracted `Nebulah-Link.cmd` started the bridge, and Chrome connected automatically to `dash.xex`. The second-PC video does not establish the recorded archive's exact bytes. |
| Settings and permissions | PASS in Chrome and host tests: blank default target still uses Neighborhood; a private IPv4 override was saved, used for a blank-target reconnect, and then cleared. Host tests prove an explicit target wins over that override. Profiles render as selectable cards, and a write lock blocked a reboot before any console command. A small red warning appeared under the command on its first press. Write access was restored afterward. PC-only Admin overrides the app lock for its bridge session; paired phone requests cannot enable or use it. XEX inspection, beta gates, recovery holds and private-data consent remain enforced. |
| Regression | PASS: 396 Python tests, 161 JavaScript tests, six PowerShell fixture scripts, JavaScript syntax checks and `git diff --check`. Settings fit a 390-pixel Chrome viewport without horizontal overflow; the desktop viewport was restored. |

**Public beta status:** Gate 1 is closed. Gates 2 and 3 passed on the primary PC and console. The second-PC video confirms launcher startup, automatic PC pairing, explicit-target connection and screen capture; automatic default-console connection after correcting Neighborhood's IP is maintainer-confirmed. The extracted source archive passed primary-PC connection, storage, screenshot, inspected-launch and reboot/reconnect smoke; the optional standalone preview passed startup and connection on this PC. PIN pairing, phone transfers and reconnection are maintainer-confirmed. The remaining public-beta checks are exact final-archive identity on the second PC, phone hash/session/target/Admin/orientation, a core smoke test on another console/Windows setup, and a real missing-prerequisite installation trial. The optional standalone build also needs a second-PC trial before distribution. Direct unload, boot slot writes and game edits remain gated for later releases. Do not label this build stable.

## Transfer and connection continuation — October 8, 2026

| Check | Result and evidence |
| --- | --- |
| Neighborhood connection | PASS: the Chrome PC tab reconnected with the target field blank and returned to connected `dash.xex`. The live adapter reported ten discovered roots; transfer trials used only the current `HDD:\` and `USB0:\` roots. |
| Disposable transfer round trips | PASS through the production Bridge dispatch and Neighborhood adapter on this console: 0, 1, 65,536 and 65,537 bytes on both HDD and USB, plus 1 MiB on HDD. Each download matched the staged bytes and SHA-256. All final files and trial partials were removed and their absence checked. These direct bridge trials do not prove Chrome's local file chooser or phone upload. |
| Empty upload repair | LIVE FAIL then PASS: Neighborhood COM `SendFile` on a zero-byte file returned `TRANSFER_CREATE_FAILED` / `0x82DA0101` after a long wait and left a zero-byte partial. A bounded XBDM `sendfile length=0` path now creates only the temporary file; the existing full readback hash and no-overwrite rename still finalize it. The corrected route round tripped empty files on both roots. |
| Transfer refusals and recovery | PASS, live: a same-name upload with different capitalization, and a normalized-name collision, were refused without changing the existing destination. A 134,217,729-byte request was refused before transfer. Cancel during PC staging created no remote file; cancel after sending retained the reported `.part`, which the explicit cleanup removed. Reconnect invalidated a staged transfer ID and created no destination. The requested PDF-style filename normalized to `Screenshot_2025-10-11_a5c19a.pdf` and round tripped after confirmation; declining confirmation sent nothing. |
| Orphan cleanup | PASS: with no browser transfer active, five exact Nebulah `nb-<24 hex>.part` files on HDD and USB were inventoried, size checked, removed and confirmed absent. This includes the failed empty-upload partial; no other console files were deleted. |
| Chrome download after bridge reload | PASS: Chrome requested the 65,537-byte disposable `HDD:\nb-browser-65537.bin` through the updated bridge. The page reported verified SHA-256 `4505c054b8767dc1ec49872a4016818ac99af98a05e51ed90652a85f37c2813e`; the actual file in Windows Downloads matched that size and digest. Both PC and console copies were then verified and removed. |
| Chrome upload file chooser | PASS after file-URL access was enabled: Chrome selected a local disposable fixture, uploaded 65,537 bytes, and reported verified console readback SHA-256 `3123afca912e156e19bcd2055eb92e944cf6e6fdb0eef16d65464342ad1f5a1a`. The Windows download matched the same hash. Same-name upload was refused; browser cancellation reported a partial that the app removed. Both test files were absent from the console afterward. |
| Responsive Chrome viewport | PASS for layout only: at 390 × 844, File transfer and Console switched to the mobile navigation and the disabled controller grid fit without horizontal overflow. At 844 × 390, File transfer had no horizontal overflow. The desktop viewport was restored. This is browser viewport evidence, not a paired real-phone session. |
| Host regression | PASS: 392 Python tests, 160 JavaScript tests, six PowerShell fixture scripts, `node --check dist/app.js` and `git diff --check`. The focused 41-test companion suite also passed after the empty-upload repair. |

Still open for a stable release: a real phone transfer/orientation trial was skipped at the maintainer's request. Direct Stream360 safe unload, DashLaunch slot save/boot, and a reversible RTE write remain gated pending isolated hardware evidence. A second console is needed for target separation; additional independent Windows/console testers are needed for the stable-release gate. Do not infer those results from the direct bridge transfers or host fixtures.

## Browser controller continuation — October 8, 2026

| Check | Result and evidence |
| --- | --- |
| Browser input with a connected controller | PASS on this console: Chrome sent D-pad down, up, A, and B through the updated bridge and Companion. Screenshots showed Dash selection and detail-panel changes. This requires a connected controller. |
| Virtual input without a controller | PASS on Dash only: after the console showed “Connect a controller to browse,” a Chrome D-pad pulse through Companion protocol v4 moved Aurora's selection from Aurora to Battlefield 4. A later press moved it back. This verifies screen response without a physical controller on this dashboard. |
| Installed Companion and popup response | PASS after recovery: the rebuilt protocol v4 XEX was measured at SHA-256 `f88ead671ef9b51b9bfbada89dc1ed3b2f838f51889bfab4943d12b92239d594`, installed as the canonical `HDD:\NebulahCompanion.xex`, and the prior canonical bytes were backed up on the PC. Production plugin loading staged a verified temporary copy. Chrome then sent a virtual A press, and before/after captures showed the dashboard's “Can't Sign In” dialog close. The console remained responsive. |
| Black Ops II multiplayer menu | NOT VERIFIED: Chrome sent a virtual D-pad pulse and the bridge confirmed XAM read the pulse, but before and after screenshots both showed XBOX LIVE selected. A bridge confirmation does not prove that a game acted on the input. |
| Capability-hook experiment | FAILED and excluded from the shipped source: adding XAM controller-capability hooks caused the console to stop answering status, module inventory, and screen capture after the first pulse. The bridge's cold reboot returned `CONSOLE_POWER_FAILED`; a physical power cycle was requested. No game compatibility is claimed from this attempt. |
| Companion crash-surface hardening | HOST/BUILD PASS at this checkpoint: the Companion now validates XAM/function/module ranges, bounds and reclaims its detour trampoline, tears down the temporary XAM hook and virtual binding after each 160 ms pulse, and reports input unavailable after an explicit stop. The RXDK build produced a structurally valid 20,480-byte protocol-v4 XEX (`bd42910c7be603edc6833f7109c4784f6cad7352ce9ed2533e902b19fe8b4c5f`). No deliberate exception or crash was sent to hardware; the later isolated pulse trial is recorded below. |

October 9 Companion exception-surface trial:

| Check | Result and evidence |
| --- | --- |
| Executable trampoline | The detour trampoline now resides in `.text`, not `.data`; the RXDK map places it at `0x91F436C8` in code section `0003`. The production-base 20,480-byte XEX has SHA-256 `ede1d08adc8889fb4ae4f2850c5397948513916c962194dfb4f490247a643118`. This is a build check, not console acceptance of that exact XEX. |
| Isolated Companion pulse | The first temporary copy at the production base failed to load with `0xC0000018` (address conflict with the installed Companion). It was not listed. An ignored local trial build at base `0x91F80000`, SHA-256 `64b81888a5bd41abf16aee7635867ecc58963bddb88092e486ae5f74a59cd81c`, was uploaded to a new HDD path and its full bytes were read back. It loaded beside the boot Companion; protocol ping returned `0x4E424C04`, input probe returned 1, one D-pad-down pulse returned 1, and the post-pulse probe returned 1. Console status and 1280 x 720 screen capture still responded. The pulse result confirms an XAM read and virtual binding, not a visible selection change. |
| Stop and cleanup | Input stop returned 0 and the probe returned 0. One direct unload returned module status `0x00000000`, but inventory still listed the trial XEX, so direct unload is **not** confirmed and was not retried. A cold reboot was accepted; fresh inventory showed the trial absent and the configured boot Companion present. The temporary trial file was hash-checked, deleted, and confirmed absent. The boot Companion file and `launch.ini` were unchanged. No deliberate CPU fault was injected. |

Open: test the new production-base XEX across a title transition after an isolated boot rollout. Native CPU exception capture and recovery of another title remain unimplemented; an unhandled fault cannot be assumed resumable.

Further live checks on this console, October 8:

| Check | Result and evidence |
| --- | --- |
| Stealth Quick Menu combination | PASS on Dash and over Skate 3: Companion accepted the `RS + D-pad down` mask (`0x0082`), and later Chrome captures showed the Nfinite Quick Menu. The combination was sent through the bridge adapter; the browser panel currently offers single-button pulses only. Captures containing account details were not saved. |
| Skate 3 title update and input | PASS for this title update: Chrome selected the highlighted Hard Drive, accepted the Xbox 2 MB update prompt, observed "Update in Progress / Downloading," then captured the Skate 3 title screen. Browser Start advanced to the autosave notice; A reached a Hard Drive storage picker. A later profile sign-in interrupted deeper Skate 3 menu testing. |
| Borderlands 2 game menu | PASS on this console: an inspected XEX launched through a single-use title ticket (Title ID `5454087C`). After the unsigned-profile notice, Chrome A entered the main menu. D-pad down moved New Game to Find Games and then Options; A opened Options; B returned to the main menu. Before/after captures showed each change. This proves game-menu input for this title and button sequence only. |
| Halo 3 title update | INCOMPLETE: an inspected Halo 3 XEX launched through a single-use title ticket (Title ID `4D5307E6`). On the 960 KB Xbox update dialog, Chrome D-pad down moved the highlight from Download Now to Cancel. The update was declined. A later launch was accepted by the bridge, but active-title status still reported Borderlands 2 and capture returned 640 x 480 static. The return-to-Dash command returned `NB-W01` and XBDM went offline. After the maintainer rebooted the console, XBDM reopened and reported `dash.xex`. Halo 3's update was not installed or verified; subsequent input trials will cancel game updates. |

The controller is a beta aid verified on Dash, Xbox overlays, and the Borderlands 2 menu. Other game menus and autonomous completion of the hardware checklist remain open. Cold reboot before removing Companion after input use; unloading it while its hook is active is blocked. After the reboot and explicit Neighborhood reconnect, the canonical Companion XEX remained on HDD, the temporary runtime copy was absent, and the module was not loaded.

## Manager and controller continuation — October 8, 2026

| Check | Result and evidence |
| --- | --- |
| Companion v3 deployment | PASS: `HDD:\NebulahCompanion.xex` was backed up, replaced with the locally built 16,384-byte XEX, and read back at SHA-256 `a26d1148d87564df59f61b2ea7af6e39f8d138f22a6966785dc150f635c141da`. A 16-hex-character runtime filename loaded and the live probe reported protocol v3 with force-release capability. The first 24-character filename exceeded the console filename limit and failed before load; it was shortened. |
| In-game manager unload | PASS for this one console and module: inspected `HDD:\MatrixMods.xex` loaded through Companion, Black Ops II multiplayer reached Title ID `415608C3`, and one manager unload removed `MatrixMods.xex` from complete XBDM inventory while the game stayed at that Title ID. Menu behavior after unload was not checked. |
| Temporary Companion cleanup | PASS after correction: a dashboard-ready connect after cold reboot removed the exact verified runtime copy and its tracking record. An earlier boot-helper connect had discarded a record after an empty listing; cleanup now waits for dashboard/title readiness and retains a record on a missing listing. Neighborhood returns full paths in listings, which the cleanup now handles. Original third-party XEX files were untouched. |
| Retired trial files | PASS: after a complete inventory showed no test modules loaded, eight earlier versioned Companion XEX copies and two disposable managed-probe XEX files were measured and removed from HDD. `Nfinite:` exposed the same storage alias and showed no remaining copies. The dedicated `HDD:\NebulahTransferTest\` folder contained exactly 12 named trial files, including a 16 MiB fixture and a `.part` file; all files and both test directories were removed and their absence verified. The documented 65,537-byte root boundary fixture was hash-matched and removed. The canonical Companion XEX and third-party originals remained. |
| Stream360 managed unload | NOT VERIFIED: a clean dashboard load through Companion and COD4 launch delivered 168+ JPEG frames; Stream360 stayed listed. `prepare-unload` sent its command, but `SAFE_TO_UNLOAD` was still absent after 20 seconds, so no manager unload or force release was sent. Cold reboot removed Stream360 and the temporary Companion copy; the console returned to `dash.xex` and a complete inventory showed neither module. The Stream360 safe-signal behavior needs investigation before an unload trial. |
| Browser controller input | SUPERSEDED by the controller continuation above. At this earlier checkpoint, direct XBDM `autoinput user=0` returned `407- unknown command`. A separate Companion input adapter was subsequently implemented and tested on Dash. |

Host regression passed: 388 Python tests, 160 JavaScript tests, `node --check dist/app.js`, `node --check dist/companion.js`, and `git diff --check`. Chrome after reload showed one `NebulahCompanion.xex` inspected card and no versioned Companion cards. The old bridge process still owns TCP 8765, so the new force-release backend and UI cannot be exercised together in Chrome until that process exits. Force release remains untested on hardware because the managed unload succeeded; do not infer safety for other modules from the MatrixMods result.

Status: local testing, not a stable-release certification. The October 7 live trial below is limited to one console and one phone.

## Live game editing start — October 8, 2026

| Check | Result and evidence |
| --- | --- |
| New workspace tab | PASS in Chrome: **Live game editing** appears beside RTE / RTM. With the dashboard running it showed Title ID `FFFE07D1`, no reported game mode and a disabled COD4 check. |
| COD4 live context | PASS, read-only: an inspected `USB0:\Games\Call of Duty 4 Modern Warfare\default.xex` with an unknown reviewed-build status launched through the normal single-use title ticket. Chrome observed Title ID `415607E6`; the new tab checked `rte/status` and showed the unique `default.xex` module at `0x82000000`, 26.9 MiB mapped. The accepted launch did not prove the exact executable path. |
| On-disk XEX measurement | PASS through the updated bridge in Chrome after an inspected COD4 launch: DashLaunch 3.21 mapped the process path from `\Device\Mass0\...` to the discovered `USB0:` root. **Live game editing** measured 4,145,152 actual file bytes, SHA-256 `f6b848ac4ecf2b12881223e4c3cd63c49ae36e1fadc6f2179428033274602739`, Title ID `415607E6` and Media ID `15E8CF88`. The hash matches the inspected launch file. Scope is `on-disk-xex-only`; loaded code and active title update remain unknown. |
| Screen-capture shortcut | PASS in Chrome after reload: the Live game editing shortcut opened the existing Console screen-capture panel, and its Capture screen action reported one 1280 × 720 frame. No class name, rank, unlock or game-mode change was sent, so there is no edited game state to verify visually. |
| Editing gate | PASS for absence of unsupported controls: no rank, prestige or game-mode write is offered. The local AppNET source obtains mutable encrypted offsets from a service and does not establish a reviewed address for this build. Active mode, title update and loaded-code identity remain unverified; existing RTE write routes remain beta-gated before console I/O. |

Full host regression passed: 375 Python tests, 152 active JavaScript tests, `node --check dist/app.js`, `node --check dist/rte.js` and `git diff --check`. The live tab check proves read-only module context on this console, not a safe game edit.

## Power and privacy continuation — October 8, 2026

| Check | Result and evidence |
| --- | --- |
| Shutdown and manual power-on | PASS for physical outcome and recovery, with an unconfirmed command response: one shutdown sent while JRPC2 was listed and no transfer was active returned NB-W01. XBDM TCP 730 stopped answering, the app later reported NB-C03, cleared the running title and disabled power controls. The maintainer confirmed the console was off, powered it on, and the PC then reached TCP 730. Chrome re-paired without a token and reported `dash.xex` / `FFFE07D1` with live temperatures. NB-W01 remains an honest record of the lost command reply; no shutdown retry was sent. |
| Offline plugin state | BUG FOUND and fixed: after the failed status poll, Plugins still displayed the prior 12 live module names and enabled Load buttons. Connection loss now invalidates the plugin workspace, clears its runtime inventory and controls, and prevents an offline inventory request from restoring stale names. A DOM regression passes; after reload and console recovery, a fresh Chrome inventory displayed 14 live module names and two saved inspections. All 150 JavaScript tests and syntax checks for `dist/app.js` and `dist/companion.js` passed. A second live disconnect with the new asset was not induced. |
| Optional private display | PASS for this one consented browser read: the dialog required fresh confirmation, the displayed value had the expected 32-character uppercase hexadecimal format, and a boolean-only check found no copy in visible status or Activity fields. No value was returned in test output or recorded here. After 65 seconds the dialog was closed, its result hidden and its value empty. The earlier cancel test also caused no read. Browser local-storage inspection was unavailable in this Chrome control surface; code and host tests enforce no storage/log inclusion. |
| Folder favorite | PASS, live: saving `HDD:\NebulahTransferTest\` twice produced one favorite. Open folder navigated to that exact path. Removing the temporary favorite restored the prior favorite list; no console file was removed. |
| Saved game label after power cycle | PASS, live: Overview still showed the existing Black Ops II `default_mp.xex` favorite with its Multiplayer mode, and Recent launches retained the confirmed Title ID label. A bridge-process restart persistence check was attempted separately but not completed: Windows denied stopping the supervised Python child, and the same PID kept TCP 8765 open. No alternate stop method was used. Prior supervised restart evidence remains below. |
| DashLaunch after power cycle | PASS, read-only: DashLaunch again reported `HDD:\launch.ini` active at 12,727 bytes with SHA-256 `391f975ce6b2341c8ffd7e788577319afb8178a90da2cbe4ce04f7ddffadff50`. The same five plugin slots appeared, with slot 5 empty. No active-file switch, slot edit or reboot for a new slot was attempted. |
| Phone PIN continuation | SKIPPED at the maintainer's request. No new Phone PIN was created or shown, and no new phone pairing was attempted in this continuation. Earlier phone reports and host session checks remain below. |

The remaining live gates still need an isolated console trial: direct Stream360 unload, DashLaunch slot save and boot confirmation, and a reversible RTE write at an independently verified disposable address. The current bridge blocks those routes before console I/O. Phone orientation/session checks and two-console separation require those devices. The ChatGPT Chrome extension still blocks selecting a local upload file without its separate file-URL permission. A verified `.bin` download now saves from the loopback PC URL.

## Neighborhood default and connection toast — October 8, 2026

| Check | Result and evidence |
| --- | --- |
| Default console | PASS on this PC: Neighborhood's stale default was changed to the maintainer's current console address. A direct blank-target bridge connection resolved to the new IP. A fresh Chrome tab on a temporary updated bridge at `127.0.0.1:8766` connected automatically with the target blank and showed COD4 Title ID `415607E6`. Chrome also connected with a manually entered target; after refresh, the connection dialog target was blank again and saved profiles remained available. The supervised bridge at port 8765 remains on its older loaded Python code because Windows denied this account permission to stop its process; it needs its next normal restart to load these changes. |
| Console toast | PASS for JRPC2 command acceptance: a direct blank-target connection returned `connection_toast: accepted` for `Nebulah Link connected`. Chrome connected through the same updated bridge and captured a 1280 × 720 game frame afterward, but the overlay was not visible in that XBDM frame. The maintainer confirmed the toast on the physical console. |
| Disposable transfer file chooser | BLOCKED in Chrome: the file chooser opened, but setting a temporary 65,537-byte local fixture was denied because the ChatGPT Chrome extension lacks access to local file URLs. No upload or console write began; the local fixture was removed. Transfer cancellation and overwrite refusal remain unverified in the PC browser. |
| PC Chrome download | PASS through updated bridge at `127.0.0.1:8766`: Chrome saved `HDD:\boundary-65537.bin` as a 65,537-byte PC file. Its SHA-256 `321e1bf678a013050fc14bd0673c3ae989facee59a9cc0a8d4aed4b0df8da635` matched the bridge verification; the disposable PC copies were removed after validation. Repeating the same download from the existing LAN URL produced the bridge's verified result but no new saved PC file. The bridge now listens on both the selected LAN address and loopback, with one serialized request loop; a temporary updated dual listener was live-tested on port 8766, the LAN page returned HTTP 200. The supervised bridge on port 8765 still needs a normal restart to load this change. |
| Host gates | PASS: 379 Python tests and 156 active JavaScript tests. `node --check dist/app.js`, `dist/companion.js` and `dist/session.js` passed. |

## Latest PC browser continuation — October 7, 2026

| Check | Result and evidence |
| --- | --- |
| Shutdown attempt | PARTIAL, live: `JRPC2.xex` was observed in the 12-name XBDM inventory and File transfer showed no active job. One confirmed shutdown command returned NB-W01, “Console power command unconfirmed.” No retry was sent. A later status request returned NB-C03, XBDM TCP 730 did not answer, and the browser disabled all power controls. Connection loss is consistent with shutdown but does not prove the console is physically off. The power light and subsequent manual power-on/reconnect need on-device confirmation. |
| Gated-operation host proof | PASS, synthetic: 17 plugin-adapter, 7 DashLaunch, 10 RTE, 5 browser-session and 18 transfer recovery/interruption/cleanup tests passed in focused runs. The public-beta gate still rejects direct unload, slot preview/save and RTE writes before console I/O. These tests do not replace the isolated live trials. |
| Host fixtures | PASS: all six PowerShell fixture scripts (`dispatch`, `transfers`, `telemetry`, `module_inventory`, `launch_ini`, `chunk_fallback`) exited 0. These are synthetic checks, not console compatibility proof. |
| Search and inspected launch | PASS, live Chrome: Quick Find resolved COD4 by name, Title ID `415607E6` and saved USB0 path. The selected `default.xex` was re-inspected, then launched through the single-use title ticket. Status reached `default.xex` / `415607E6`; Recent launches kept the conservative “Title ID confirmed; executable not confirmed” label. Structural validation is not cryptographic verification. |
| RTE and on-disk build | PASS for read-only live module access: COD4 reported a 26.9 MiB mapped module at `0x82000000`; the mapped header and a bounded 32-byte read succeeded, and a 10-second watch refreshed before navigation stopped it. The on-disk report failed closed because the process path was `\Device\Mass0\...`, not an absolute path on a discovered storage root. A positive on-disk build measurement remains unverified. No memory write was sent. |
| RTE title switch | PASS, live Chrome: while the COD4 RTE tab stayed visible with a 32-byte watch enabled, a second paired Chrome tab launched an inspected `HDD:\Games\Call of Duty Black Ops II\default_mp.xex` (SHA-256 `312355bab33404c23d515f3cdf726b177546d125a3f77d35980b582f885842ab`, registry unknown). The RTE tab observed the outgoing title change, turned the watch off, cleared the address and latest bytes, then displayed `default_mp.xex` / Title ID `415608C3` with the watch still off. The console remained connected in that tab. This proves watch cancellation for this one live title transition; it does not prove the new game's compatibility beyond the observed launch. |
| PC session idle and refresh | PASS, visible Chrome tab: after more than 330 seconds without browser input, the page still showed a connected `default_mp.xex` session. Reload first rendered its normal offline placeholder, then automatically paired and reconnected to Title ID `415608C3` without entering a token. A hidden-tab and phone idle check remain separate. |
| Plugins and viewer controls | PASS, live read-only: 12 loaded module names appeared. Inspected `HDD:\JRPC2.xex` was marked loaded with path unknown and offered no duplicate Load button. The temporary inspection card was removed, leaving the console file and module unchanged. With Stream360 unloaded, Start receiver, Enable/Disable audio and Stop receiver changed state; frame count stayed zero. Prior live Stream360 evidence is recorded below; direct unload is still unconfirmed. |
| Game candidate | PASS, live Chrome: BioShock's saved USB0 XEX measured Title ID `545407D8`, Media ID `44E704F7`, 13,021,184 bytes and an actual-byte SHA-256. Generated/exported candidate remained `state: candidate`, `unmodified: false`, with provenance explicitly unverified. Editing provenance or closing preview cleared the pending export. Cached cover/title and a later online lookup did not create a reviewed baseline. The candidate remains in local data for review; it was not added to the reviewed-build registry. |
| Transfer picker and favorites | PASS: the download picker searched `HDD:\boundary-65537.bin` and filled that path while the upload destination stayed `USB0:\Games\Call of Duty 4 Modern Warfare\`. A temporary favorite for the disposable file appeared in Overview and was removed; the prior favorite remained. Removal initially left a stale “Favorite saved” notice. The removal action now reports “Favorite removed”; Chrome retest and all 149 JavaScript tests passed. |
| USB, alerts and power dialogs | PASS: read-only USB tools reported one online 931.51 GiB Sabrent SSD with a healthy mounted volume. A CPU threshold below the live 63 °C reading raised an in-app alert; restoring 80 °C and disabling alerts cleared it. Warm reboot, cold reboot and shutdown each opened a confirmation dialog; each was canceled, leaving COD4 running. |
| Private consent and browser limits | PASS for cancel: the optional CPU-key dialog closed without displaying a value. The 134,217,729-byte upload fixture could not be selected by the Chrome automation extension because local-file URL access is disabled; no upload began. Chrome marked the verified 65,537-byte `.bin` download unsafe, so a saved PC copy was not confirmed and the warning was not bypassed. The attempted viewport override did not change the observed page width. Browser permission review then denied a direct DevTools device-emulation request; no alternate route was attempted. Phone layout needs a real phone. |

Remaining release blockers requiring an on-device or differently permitted trial: direct Stream360 unload; DashLaunch slot save/reboot and active-file switch; RTE reversible write; same-target versus wrong-target phone session boundaries, idle phone session, orientation and phone controls (phone pairing skipped in this continuation); two-console profile separation; transfer cancellation and overwrite refusal with selectable local files; and a confirmed PC browser save of the disposable download. Chrome end-to-end COD4 on-disk measurement passed on October 8, as recorded above. Keep the direct unload, slot save and RTE write beta gates paused until their individual hardware trials pass.

## Browser smoke continuation — October 7, 2026

| Check | Result and evidence |
| --- | --- |
| Host gates | PASS: 374 Python tests, 149 JavaScript tests, and syntax checks for `dist/app.js`, `dist/companion.js`, `dist/session.js`, `dist/theme.js` and `dist/rte.js`. These do not prove hardware behavior. |
| PC browser pairing | PASS after page reload: the LAN page paired through Neighborhood and showed a connected dashboard with live Title ID `FFFE07D1`. An earlier tab state was unpaired; the plain URL recovered without entering a token. |
| RTE read and watch | PASS, live read-only: the dashboard XEX module reported a bounded region, a four-byte read at its reported start succeeded, and leaving RTE cleared the watch and latest result. No memory edit was sent. A stale title was observed while unpaired; `rteReset` now clears the displayed title and ID, with a browser regression test. The disconnect display fix has host proof only. Title switching without a disconnect remains untested. |
| Storage | PASS, live read-only: Neighborhood and direct XBDM listed the same seven current roots. Storage health marked two historical roots unavailable while retaining their saved records, and reported three groups of matching launcher bytes. HDD root browsing returned 69 entries. No console file was changed or removed. |
| Fixture download | PARTIAL: the bridge and page verified the existing disposable 65,537-byte file and reported SHA-256 `321e1bf678a013050fc14bd0673c3ae989facee59a9cc0a8d4aed4b0df8da635`. Chrome then marked the file unsafe to download, so a saved browser copy was not confirmed. The page now labels this state as verified bytes with a browser save request, not a completed save. The Chrome warning was not bypassed. |
| DashLaunch and Games | PASS, live read-only: DashLaunch verified one active root `launch.ini` and displayed all five plugin slots; slot editing remained paused. Games displayed 62 saved installs. No scan, launch, module action, power command or INI write was sent. |
| Phone layout | NOT TESTED: Chrome's viewport override left the observed page at desktop width; a real phone check is still needed. |

Public-beta gate: direct module unload, DashLaunch plugin-slot preview/save and RTE four-byte edits are paused at the bridge before console I/O. The five slots and RTE reads remain visible. Re-enable these actions only after their individual live console trials pass.

Bridge lifetime check: the October 7 process started at 17:00:39 and reached heartbeat #136 at 18:08:40, an observed 68 minutes and 1 second with continued status requests. The earlier vanished bridge has no preserved final heartbeat, exit code or Windows crash event, so its runtime cannot be calculated and no pre-failure restart threshold is justified.

Release-branch recovery smoke: a single supervised phone bridge started at 18:14:55 with a connected dashboard and wrote 30-second uptime records. With no transfer active, its Python child was stopped after heartbeat #7 at 18:18:25; the wrapper logged exit `-1`, retried after three seconds, and a replacement was READY and reconnected at 18:18:33. A second idle child stop after heartbeat #5 at 18:21:03 recovered at 18:21:30. TCP 8765 had one listener after each restart. PC browser auto-pair passed; the maintainer confirmed the open phone tab reconnected to the same console without a new PIN after the second stop. No game, plugin or console power command was sent.

Release-branch transfer smoke: after the second bridge recovery, Chrome downloaded the disposable 65,537-byte `HDD:\boundary-65537.bin` and reported `Completed` with SHA-256 `321e1bf678a013050fc14bd0673c3ae989facee59a9cc0a8d4aed4b0df8da635`. This verifies a normal post-restart console read, not interruption of an active transfer.

Unified launcher smoke: `Nebulah-Link.cmd` started the bridge from saved local phone/Chrome preferences, opened Chrome, paired and reconnected the console with one TCP 8765 listener. Console → Launcher settings loaded the same three preferences and saved them through the PC-only route; a simulated phone request was denied in HTTP tests. The administrator firewall helper and a first-run machine without Python/Neighborhood were not exercised on hardware.

## Onsite continuation — October 7, 2026

| Check | Result and evidence |
| --- | --- |
| Bridge recovery | PASS for current session: Chrome returned connection refused, no Python bridge process or TCP 8765 listener remained, and no matching Windows application crash event or prior exit log explained the exit. One local bridge was started; its log reports `READY`, heartbeats, successful status requests and a connected dashboard. The previous exit cause remains unknown. |
| Phone bridge-restart handoff | PASS, maintainer report: refreshing the existing phone tab after this bridge restart reconnected automatically without a new PIN. Wrong-target and grace-expiry rejection remain host-only. |
| COD4 installed content | PASS, read-only browser trial: Title ID `415607E6` found two `Trainer(RETROBYTE).xex` candidates, one under `HDD:\Aurora\User\Trainers\415607E6\` and one under `Nfinite:\Aurora\User\Trainers\415607E6\`, each listed as 69,632 bytes. No COD4 title updates, mods or mod menus were found in the bounded search. Candidate listing does not establish compatibility or active state. |
| COD4 and Stream360 | PASS, live: the freshly inspected COD4 XEX retained SHA-256 `f6b848ac4ecf2b12881223e4c3cd63c49ae36e1fadc6f2179428033274602739`; one inspected launch reached Title ID `415607E6` and `default.xex`. The Stream360 XEX retained SHA-256 `f9ca633356554a0d5f8c2fd5a027ca075d5ac6db91dae6fc5b3c4527c59374fb`; one module load reported runtime path `Usb:\Xbox360Stream.xex` and appeared in XBDM. The receiver displayed JPEG video and counted 2,262 frames. After Enable audio, it counted 2,782 audio packets; the maintainer confirmed audible COD4 sound in Chrome. Exact running COD4 executable path was not confirmed. |
| Stream360 safe unload | FAIL, live: Prepare received `SAFE_TO_UNLOAD`. One direct unload returned module status `0x00000000`, but the XEX stayed in XBDM after the confirmation window and a read-only refresh. The browser reported NB-M03 / `MODULE_UNLOAD_FAILED`, phase `module-inventory`, HRESULT `0x80131501`; no second unload was sent. The in-app cold reboot was accepted, Neighborhood reconnected to `dash.xex`, and the refreshed 13-name XBDM inventory did not include `Xbox360Stream.xex`. This proves cold-reboot cleanup, not direct-unload success. |
| 128 MiB + 1 byte refusal | PASS, maintainer-selected Chrome trial: the local fixture was 134,217,729 bytes. File transfer showed `Transfer failed. Maximum transfer size is 128 MiB.` at 0 progress. The bridge log recorded no upload action for this attempt. The upload confirmation was cleared afterward. |
| Phone transfer round trip | PASS, maintainer report and PC console-directory check: the phone downloaded `HDD:\boundary-65537.bin` with SHA-256 `321e1bf678a013050fc14bd0673c3ae989facee59a9cc0a8d4aed4b0df8da635`, then uploaded the copy into `HDD:\NebulahTransferTest\` as `phone-round-trip-20261007.bin`. The phone reported the same upload SHA-256 after the filename change, and a fresh PC browse found that exact file at 65 KB. The phone's initial “Connect a console to browse files” placeholder was misleading: tapping the main Browse control loaded folders. The connected-state hint now says to choose a root and tap Browse; Chrome verified it after reload. |
| RTE watch during dashboard return | PARTIAL, live: COD4 Title ID `415607E6` exposed a 26.9 MiB mapped module at `0x82000000`; a bounded four-byte read succeeded and the 10-second watch refreshed. Return to dash warm reboot disconnected Neighborhood, clearing the watch, address and last read before reconnecting at `dash.xex`. A title change without disconnect remains untested. No memory edit was sent. |
| Matching title-update candidate | PASS for package comparison, live: the 111.3 MiB `HDD:\Content\0000000000000000\4156091D\000B0000\tu00000005_00000000` package reported Title ID `4156091D`, Media ID `33B8D0AD`, version `00000005` and SHA-256 `de5c4c1f91cc6b3f23fd564038662b667cec4aee0a8cc4615e9e0b1cfbb29bc4`. The app reported **Media ID matches saved game**. This is structural header and Media ID comparison only; active state, signature and compatibility remain unverified. No package was activated or changed. |
| DashLaunch active file and slots | PASS for read-only browser display: DashLaunch selected `HDD:\launch.ini` as active this session, 12,727 bytes, SHA-256 `391f975ce6b2341c8ffd7e788577319afb8178a90da2cbe4ce04f7ddffadff50`. The five slots displayed `Hdd:\xbdm.xex`, `Hdd:\Nfinite.xex`, `Hdd:\JRPC2.xex`, `Hdd:\RPC.xex`, and empty. The UI distinguished filename observations from source-path proof; `Nfinite.xex` was not observed in the live module-name list. Review plugin changes stayed disabled with no edits. Slots were then restyled as inspected-file cards. Chrome checks at 390 × 844 and 844 × 390 showed one and two card columns with no horizontal overflow; the maintainer confirmed the new cards and Browse XEX buttons fit and read well in both phone orientations. Console-side DashLaunch UI comparison and a saved plugin-slot change remain pending. |
| DashLaunch plugin-slot preview | PASS, read-only browser trial: Browse XEX selected `HDD:\XRPC.xex` for empty slot 5. The preview showed `(empty) → HDD:\XRPC.xex`, review status `unknown`, and actual-byte SHA-256 `11fc1d4964368134ca299d42dba239c656ad9c30fe7a7acf2de8891183265b64`. Cancel closed the dialog. After clearing the draft, Check active file still reported the same 12,727-byte `HDD:\launch.ini` hash and slot 5 remained empty. No save, module load or reboot was sent. |
| Pending browser and console trials | Title-switch watch cancellation without disconnect remains pending. |

## Autonomous continuation — October 7, 2026

| Check | Result and evidence |
| --- | --- |
| Bridge and Neighborhood | PASS, live: the first sandboxed bridge could not open LAN sockets (`10013`); a single bridge with LAN access connected and reported live dashboard Title ID `FFFE07D1` plus supported temperatures. The failure was a host execution boundary, not evidence of a console outage. |
| Storage comparator | PASS, live repeat: Neighborhood and direct XBDM reported the same nine roots. No storage was changed. |
| Library identity and covers | PASS, read-only: Games showed 62 installs (50 games, 4 homebrew, 6 plugins, 2 stealth services). Local cache contains 49 community title records with covers and 168 saved XEX inspections. These are display metadata, not cryptographic trust. |
| Aurora title fallback | HOST PASS: bounded, read-only SQLite copy accepts only `TitleId` and `TitleName` for missing measured game IDs; conflicting names are skipped. LIVE LIMITED: Aurora's 241-row `ContentItems` schema was inspected without changing the console. The current 50 game cards already have cached names, so Identify imported zero names. A positive hardware import awaits a newly discovered game with no community title. |
| Discover expansion | HOST PASS: age rating, series, developer and online/local co-op query validation, detail parsing, same-name saved-install hints, and IGDB cover image policy. BROWSER PASS: the new filters render. LIVE PENDING: no Twitch/IGDB credentials are configured on this bridge PC. A suggested match must be checked against the console Title ID. |
| Live viewer audio | HOST PASS: PCM is requested only after Enable audio, bounded packets stay behind the paired browser API, and 16-bit stereo decoding passed. BROWSER PASS: Start receiver, Enable audio, Disable audio and Stop receiver all changed state correctly while no module was loaded. LIVE PENDING: no console sound or receiver reconnect was claimed. |
| Module safety | OBSERVED: inspected USB0 Xbox360Stream card says Not loaded after the previous cold reboot. No game, module, power or DashLaunch action was sent in this continuation. Direct unload remains unconfirmed. |

## COD4, capture and 360Stream continuation — October 7, 2026

| Check | Result and evidence |
| --- | --- |
| COD4 RTE preflight | PASS, live: `415607E6` with running `default_mp.xex`; mapped module start `0x82000000` returned an `MZ` header. This is a read-only access check, not build or mod-offset verification. |
| Xbox screen capture | PASS, live: Chrome Console captured and displayed one 1280 × 720 XBDM still frame. PNG decoding also passed directly. The bridge did not save the image. |
| 360Stream video | PASS, live: Chrome displayed JPEG frames and the receiver counted more than 9,000 video frames. The maintainer confirmed the viewer works. Audio playback remains pending. |
| 360Stream unload | BUG FOUND, FIXED LOCALLY, LIVE RETEST PENDING: the vendor sent `SAFE_TO_UNLOAD` then disconnected as expected. Nebulah cleared its safe flag, so Unload was disabled while XBDM still listed the module. The receiver now retains that acknowledgement until unload, stop or a new peer. The bridge restarted after the old proof was lost; no new unload was attempted. |
| Loaded XEX display and module toasts | PASS, Chrome/host tests: observed loaded `.xex` names render green in the live inventory; saved-file copies remain path-uncertain. Confirmed load/unload and unload-failure toasts have browser tests. |

## Connected continuation — October 7, 2026

The earlier offline result came from an agent-started bridge whose tool sandbox blocked outbound console sockets. The replacement bridge has LAN access; PC pairing, console connect and status succeeded. It remains running for further trials.

| Check | Result and evidence |
| --- | --- |
| Host gates | PASS: 344 Python tests, 136 JavaScript tests, `node --check dist/app.js`, and all six PowerShell fixture scripts. The Python suite was rerun after stopping the single live bridge because its startup tests intentionally reject a second instance; the bridge was then restarted. Fixtures alone do not prove hardware behavior. |
| Direct storage comparison | PASS, live: Neighborhood and direct XBDM returned the same nine roots: HDD, USB0, GAME, NfiniteData, SysCache0, D, media, USB and Nfinite. File operations still use Neighborhood. |
| Storage health | PASS for connected-state read: all nine roots reported available; saved records remained present. Four matching-XEX groups were reported. No USB was detached in this continuation. |
| DashLaunch and modules | PASS, read-only: `HDD:\launch.ini` was active at 12,727 bytes. Slots 1–4 listed xbdm, Nfinite, JRPC2 and RPC; slot 5 was empty. The Nfinite XEX filename was not observed among the 14 live module names, which is correctly shown as a filename-only observation. Three inspected-file cards appeared; no module load, unload or INI write occurred. |
| Game library and content | PASS, read-only: 62 installs appeared (50 games, 4 homebrew, 6 plugins, 2 stealth services). Black Ops II returned two trainer paths and two title-update candidate paths. Its 86.0 MiB HDD candidate was read and hashed; package name `Title Update Progress cache`, Title ID `FFFE07D1` and Media ID `00000000` produced **Title ID differs from saved game**. Active state and compatibility remain unknown. |
| Quick Find and RTE | PASS, live: Quick Find resolved COD4 by `415607E6`. Dashboard refresh identified `dash.xex`, Title ID `FFFE07D1`. After COD4 launch, RTE reported Title ID `415607E6`, module start `0x82000000` and 26.9 MiB mapped. Four-byte and 32-byte reads succeeded; watch refreshed and navigating away stopped it. Raw memory bytes were not retained in this report. Title-switch cancellation remains untested. |
| COD4 launch and recent history | PASS, live: `USB0:\Games\Call of Duty 4 Modern Warfare\default.xex` was re-inspected with unchanged SHA-256 `f6b848ac4ecf2b12881223e4c3cd63c49ae36e1fadc6f2179428033274602739` and launched once through the inspected-XEX flow. The bridge returned HTTP 200; live status reached `default.xex` and Title ID `415607E6`, and Overview reported the running path under `\Device\Mass0\Games`. Recent launches recorded the attempt conservatively as Title ID confirmed, executable not confirmed. Structural inspection and accepted launch do not establish cryptographic trust or broad compatibility. |
| Running-title activity | PASS after fix, live: Activity recorded `Running title changed: default.xex · 415607E6` when COD4 replaced dashboard on the second inspected launch. The accepted-launch flow had cleared the previous title on reconnect; it now retains that title through launch, while an explicit connection still resets it. Focused regression and 136 JavaScript tests pass. |
| Xbox notification | PASS, live: JRPC2 responded, the command was accepted while COD4 ran, and the maintainer confirmed the toast appeared on the Xbox after resend. |
| Stream360 receiver | PARTIAL: the receiver listened on TCP 36000 with zero frames while both inspected Xbox360Stream copies were not loaded. The maintainer chose to skip module execution and live video for now. Receiver was stopped. |
| Warm and cold reboot | PASS, live: both commands were accepted. Warm reboot returned to `dash.xex` and Neighborhood reconnected immediately. Cold reboot's first reconnect returned NB-C03 during boot; a later retry connected and reported `dash.xex`. No shutdown was sent. |
| Download picker | PASS for browsing: HDD root returned 70 entries (22 folders, 48 files), grouped folders first and alphabetized within each group. Searching `boundary-65537.bin` returned one result; selecting it filled `HDD:\boundary-65537.bin` without changing the upload destination. A second browser download reported Completed with SHA-256 `321e1bf678a013050fc14bd0673c3ae989facee59a9cc0a8d4aed4b0df8da635`, matching an existing local 65,537-byte copy. No new file appeared in the checked Downloads location; browser security policy blocked opening Chrome's downloads page to locate the artifact. **PARTIAL**, not a confirmed new browser save or round trip. |
| 128 MiB + 1 byte refusal | NOT TESTED in Chrome: the disposable 134,217,729-byte fixture exists, but the extension again blocked file selection until local-file URL access is enabled. No upload started. |
| Remaining hardware | NOT TESTED here: phone flows, shutdown, matching title-update package, module load/unload, Stream360 frames, DashLaunch edits, saved-file cleanup and title-switch watch cancellation. The initial COD4 click was stopped by automatic approval review; after the maintainer explicitly approved the exact launch, one launch succeeded as recorded above, then a second approved launch verified the Activity fix. |

## Current live trial — October 7, 2026

| Check | Result and evidence |
| --- | --- |
| Host gates | PASS: 342 Python tests, 135 JavaScript tests, `node --check dist/app.js`, `node --check dist/session.js`, `node --check dist/iso.js`, and dispatch, transfer and launch.ini PowerShell fixtures. Fixtures do not prove console behavior. |
| PC local pairing | PASS: a fresh plain Chrome URL paired on the bridge PC without entering a token. The console stayed offline; its XBDM TCP 730 did not answer. A LAN phone remains PIN-gated by host tests. |
| Local ISO inspector | HOST PASS: bounded synthetic raw/XGD3 image fixtures yielded Title ID, Media ID and disc count without reading the image payload. Original-Xbox, truncated and malformed headers were rejected. Browser file selection with a real user image remains NOT TESTED. No image is uploaded or launched. |
| PC LAN page | PASS: Chrome opened the locally hosted Console page and its private LAN URL returned HTTP 200. Phone reachability remains a phone-only check. |
| Running-title activity | HOST PASS: the browser records only changes between confirmed Title IDs using XEX basenames, drops full paths and caps the session list at 100 entries. LIVE NOT TESTED: verify dashboard-to-game and game-to-game transitions after the console reconnects. |
| Warm reboot and reconnection | PARTIAL: the web command was accepted and later the page reported connected, but XBDM TCP 730, storage discovery and all live telemetry reads failed. `OpenConsole` alone had falsely marked it connected. The bridge now refuses status when both storage and live telemetry fail; a read-only live retry returned `CONSOLE_OPEN_FAILED`. Console-side reboot completion and recovery remain unverified. |
| Direct XBDM storage comparison | HOST PASS: bounded `drivelist` parsing and Neighborhood difference report passed fixtures. LIVE NOT TESTED: the console's TCP 730 is not answering. Compare roots in Console → Connection check after the console is reachable; a failed direct probe must not switch file operations away from Neighborhood. |
| Games identification popup | PASS: the bottom-left completion popup appeared. The current saved library needed 0 XEX reads and 0 title lookups; this run did not test a newly unread game. |
| USB library scan | PASS for correctness: a fresh selected `USB0:\` resync completed with 57 XEX files, 0 unavailable/incomplete, and a follow-up identification pass with 0 new XEX reads or title lookups. Wall time was about 143 seconds, versus about 128 seconds in the earlier run. This is no demonstrated speedup; the scan still visits hundreds of folders through batches of at most eight Neighborhood directory calls. |
| Storage health | PASS, live: with USB removed, `USB0:\` and its `USB:\` alias showed unavailable while 58 and 57 saved files, respectively, remained in the library. HDD stayed available and the console connected. After reattach and rediscovery, both aliases returned to available with the same saved-file counts. No records were deleted. |
| COD4 title launch | PASS: `USB0:\Games\Call of Duty 4 Modern Warfare\default.xex` passed structural inspection and its single-use launch was accepted. Status reached Title ID `415607E6` and `default.xex`; the exact running path was not confirmed. Do not use the Black Ops II `default.xex` as the launch baseline; it returned to dash. Its multiplayer entry is `default_mp.xex`. |
| RTE / RTM on PC | PASS: while Title ID `415607E6` ran, module base `0x82000000` was reported, 4-byte and 32-byte reads succeeded, and watch refreshed. Navigating away stopped watch. No raw bytes were recorded here. Title-switch cancellation remains NOT TESTED. |
| RTE / RTM on phone | PASS, maintainer report: Refresh title displayed a Title ID and the page fit in portrait and landscape. The exact reported ID, phone memory reads, watch cancellation and title-switch handling were not verified. |
| Phone Games layout | PASS, maintainer phone retest after refresh: cover art fits in both portrait and landscape. Sidebar scroll worked in an 844 × 390 browser viewport. Phone identification notification appeared. PIN, transfer and Quick Find trials remain separate. |
| Desktop Quick Find | PASS: searching COD4 by Title ID `415607E6` and by `USB0:\Games\Call of Duty 4` path returned the same saved game; opening the result navigated to Games. |
| Phone pairing and Quick Find | PASS: Games and Find showed COD4 after pairing. The first upgrade restart needed one new PIN because the old process had no handoff. On the second restart, the maintainer confirmed the phone reconnected automatically without another PIN. Quick Find retains “Loading saved installs” while its request is pending. Wrong-target and expired-handoff rejection remain host-tested only. |
| Favorite toggle | PASS: adding COD4 raised Favorites from 0 to 1, reloading the library retained it, and removing it returned the count to 0. The original state was restored. Bridge-restart persistence, folder favorites and duplicate prevention remain NOT TESTED. |
| Recent launches | PASS: COD4 appeared under Recent launches after its accepted launch. A separate homebrew launch and restart persistence were NOT TESTED in this run. |
| In-app temperature alert | PASS, live browser: with alerts temporarily enabled and CPU threshold 60 °C, a reported 63.0 °C reading showed the alert. Restoring the original disabled state and 80 °C threshold cleared it. No heating test was performed. |
| Same-title cards | PASS, read-only: `GTA 4 Episodes from Liberty City` and `GTA IV` have different measured XEX SHA-256 and Media IDs, so same-hash deduplication keeps both. The saved collection also has a `USB:` GTA IV path without a community title. Cards with the same display title now gain a folder hint, or a root hint when folders match. Saved titles, categories, hashes and launch rules do not change. Live browser rendering awaits console reconnection. |
| 128 MiB + 1 byte upload refusal | NOT TESTED in the live browser: the 134,217,729-byte disposable file exists locally, but Chrome's automation extension refused the file chooser because local-file access is disabled. No upload was started and no console file was written. Host transfer-limit checks still pass. |
| Plugin inventory and file picker | PASS, read-only: 17 running module names and three inspected-file cards appeared. The picker listed HDD folders and XEX files. No module was loaded or unloaded in this run; prior Myten unload failure remains open. |
| Library plugin boundary | PASS, read-only browser check: JRPC, JRPC2, XBDM, Nfinite and other known module cards show **Open Plugins** and no title **Launch** action. This does not test a forged API request or a new module load. |
| Unread cleanup preview | PASS: the live preview counted 0 unread game entries after resync and made no changes. A nonzero removal, saved-label preservation boundary, and rediscovery after removal remain NOT TESTED. |
| DashLaunch active file | PASS, read-only: `HDD:\launch.ini` verified at 12,727 bytes; slots 1–4 showed xbdm, Nfinite, JRPC2 and RPC, and slot 5 was empty. No active-file switch, slot write or reboot was attempted. |
| Installed game content | PASS for discovery: Black Ops II showed two trainer paths and two title-update paths; COD4 showed two trainer paths and no title update. These are candidate files, not active-state or compatibility proof. |
| Title-update inspection | PASS for bounded read and mismatch detection: after raising only this action's cap to 128 MiB, the 86.0 MiB file under Black Ops II's `000B0000` folder read and hashed successfully (SHA-256 `505e23b573e08cc6ffec3e950f03fca0b4f855a0e78e1469917370819473278e`). Its STFS header claims Title ID `FFFE07D1`, Media ID `00000000`; the app correctly reports **Title ID differs from saved game**. `FFFE07D1` is the Xbox 360 Dashboard Title ID, so folder placement did not establish this as a Black Ops II update. The read-only parser now also displays bounded STFS package/title names (offsets checked against local RustyBox source); live names on this candidate await reconnection. XEX inspection remains capped at 64 MiB. A valid matching package and invalid STFS package remain NOT TESTED on hardware. |
| Stream360 | FAIL for live output: receiver listened on TCP 36000 with 0 frames and no console connection for over 20 minutes. It was stopped after the trial. Module load, safe unload and browser video were not retested. |
| Other hardware rows | NOT TESTED in this run: transfer size boundaries and cancellation, profile/two-console separation, plugin load/unload, DashLaunch writes, optional CPU-key display, phone transfers, and a matching/invalid title-update package. Warm reboot is partial above; USB detach/reattach passed above. The browser file chooser blocked the 128 MiB + 1 byte trial. Keep these pending until the console or required hardware/browser surface is available. |

## Trial 18 — phone PIN and mobile checks

1. Double-click `Start Nebulah Link.cmd` and connect the PC browser to the intended console.
   Choose **Show Phone PIN** in the PC navigation. Open the LAN URL on the phone,
   choose **Enter Phone PIN**, and enter the six-digit code. Confirm it joins the
   current console without a terminal token or second `connect`.
2. Pair another private phone tab with the same PIN. Reopen **Show Phone PIN**
   on the PC; it should show the same PIN while the bridge runs.
3. Reconnect the PC, including to another console, then pair another phone tab.
   It should show the current console. A wrong Origin or disconnected console must
   reject pairing. A remote phone must not create or reveal the PIN. Five bad PINs
   from one device must block that device for 15 minutes.
4. Leave PC and phone idle beyond 300 seconds, then refresh both. Their sessions
   should remain paired. Sign out one browser: the other must stay paired. Stop
   and restart the LAN bridge, reconnecting the same explicit console target
   within 180 seconds: the phone cookie should resume without a PIN. The old
   PIN must be refused. Repeat with another target or after the grace period:
   the old cookie must be refused.
5. On the phone, switch HDD, USB and all storage; inspect status and storage
   health. Disconnect USB while Ethernet stays connected: show unavailable root
   without deleting saved records. Confirm launch and browse still work.
6. Test portrait/landscape, Games cover/list, long names, Menu and Quick Find
   by name, Title ID and path. In landscape, swipe the sidebar to its last item
   without moving page content. Controls should fit and old console results
   should not return after reconnect.
7. Upload and download one disposable file; compare SHA-256 and confirm an
   existing destination is refused. Inspect a title update and preview a
   mod/trainer placement without activating or writing it.

Phone PIN is reusable until the bridge closes. Keep it on your trusted LAN and
do not include the PIN or pairing token in trial reports. Record
**PASS**, **FAIL** or **NOT TESTED** for each step, plus phone/browser and safe
reproduction details. User-confirmed earlier phone link, game/app launch and storage
browsing are evidence for those flows; remaining checks need on-device trials.

### Trial 18 reported results — October 6, 2026

- PASS on prior link build, maintainer report: mobile checks 1–4 covered link
  reuse, reconnect/restart, idle expiry, storage switching, storage health,
  portrait/landscape layout, Menu and Quick Find. New PIN/persistent-session
  behavior needs its own hardware trial.
- PASS, maintainer report: game/app launch and storage browsing work on phone.
- PASS, maintainer report: storage health shows available storage; a previously
  scanned USB device is shown as unreadable after removal.
- PARTIAL PASS, maintainer report: a phone download succeeded. Another filename
  failed after tapping Download with NB-A03, ADAPTER_OPERATION_FAILED,
  HRESULT 0x82DA0002 at phase `operation`. Search found files that the picker
  did not show without scrolling its inner list.
  Picker now opens at a freshly discovered storage root and uses one scroll area
  on phone; download metadata has an exact-file directory-listing fallback.
  Follow-up: the PDF named `Screenshot 2025-10-11 at 3.38.24 PM.pdf` still fails
  after a reported restart, while a shortened filename downloads. Exact current
  Code/Phase/Step confirmed NB-T09 / TRANSFER_INFO_FAILED / transfer-info,
  HRESULT 0x82DA0002. The bridge now reads the exact listed file metadata
  before trying GetFileObject. Another hardware retest is still needed. User
  confirmed the file is at the HDD root. Do not mark this filename
  accepted. The same existing-file download failure was reported in the desktop
  browser, so it is not isolated to the phone UI. The user later supplied the
  console name with a non-breaking space (`U+00A0`) before `PM` rather than a
  regular space. A first bridge change exposed a Windows code-page mismatch and
  made the download picker fail with a `UnicodeDecodeError` on byte `0xFF`.
  The helper now emits UTF-8 explicitly, and the bridge decodes its raw output
  without a reader-thread failure. This requires a new console retest;
  compare SHA-256 after it succeeds.
- IN PROGRESS: remaining disposable transfer checks, title-update inspection
  and mod/trainer preview. Record results separately for each operation.
- NOT TESTED separately in this report: matching-copy assessment and saved-record
  retention after USB removal, wrong-file title-update rejection, transfer
  conflict/cancellation, and a long-name grid/list layout check.

### Follow-up transfer and library results — October 6, 2026

- PASS, maintainer report: the PDF download works after the filename/encoding
  changes; upload/download names are adjusted for console and PC compatibility.
  The file picker shows folders, subfolders and files.
- PASS, maintainer report: an upload completed with SHA-256
  `3f9e3e2ccef8b1646fc6e82ece7e795d0a4410c03d90408b7e47293b02baccfe`.
  A repeat destination was refused with "Destination exists. Choose a new
  filename; overwrite is disabled." Cancellation and tested transfer boundaries
  worked. The exact file sizes and independent hash comparison were not supplied.
- PASS, maintainer report: removed USB files appear grey and inaccessible.
- PENDING: 128 MiB + 1 byte upload refusal; a disposable local file is available
  at `.local/transfer-limit-128MiB-plus-1.bin`.
- FAIL, maintainer report: duplicate items still appear when pulling from USB0,
  USB and HDD. Confirm whether they appear under All or a single root and whether
  both copies have measured matching SHA-256 before changing deduplication policy.
  Follow-up: All storage still shows duplicate cards after Identify. A screenshot
  shows the HDD Black Ops II launcher measured, while Nfinite/USB0/USB copies
  remain unread. The local saved index has 1,148 file entries across two console
  scopes and only four measured inspection hashes; no cross-path equal hashes are
  recorded. Game inspection now uses exact directory-entry metadata before
  ReceiveFile, as downloads do. Read failures now stay visible beside the card,
  and bulk identification reports its first failure. Console retest is required
  before claiming duplicate suppression works.
- PENDING: title-update/extras check and plugin/launch-boundary check.

## Trial 16 — phone hosting

1. Stop any running bridge. Double-click `Start Nebulah Link.cmd`. Confirm its address is
   the PC's private Wi-Fi/Ethernet address, not `127.0.0.1` or a virtual adapter.
2. Open the printed URL on the PC, then on a phone on the same trusted network.
   If the phone cannot load it, run `Allow Phone Through Firewall.cmd` as administrator once and
   retry. Confirm the rule is scoped to Private, LocalSubnet, the selected address
   and TCP port. Do not change the Public profile or port-forward the bridge.
3. Connect the PC browser, create a Phone PIN in navigation, then enter that PIN
   on the phone. Browse a saved game and switch pages. Confirm PC and phone use
   separate sessions and both stay paired beyond 300 seconds of inactivity.
4. Restart the bridge. Confirm same-console sessions resume only within the
   180-second grace and the old PIN stops working. Test a wrong
   Host/Origin request only with host tests, not the console.

Record **PASS**, **FAIL** or **NOT TESTED** for PC URL, phone URL, firewall, pairing
and reconnection separately. The host check cannot prove phone reachability.

## Trial 15 — four new read-only surfaces

Host trials use synthetic adapters and DOM fixtures. Real Windows Neighborhood,
Xbox 360, desktop browser and phone acceptance remain **NOT TESTED**. Keep Ethernet
connected during console work. Do not test with private console identifiers.

| Check | Steps | Expected result |
| --- | --- | --- |
| Storage health | Scan HDD and USB, disconnect one device, then choose **Check storage health**. Reattach and repeat. | Disconnected root reads unavailable, saved records remain. Available roots can be browsed. Only measured matching XEX SHA-256 plus size appear as matching launchers; no files are deleted. |
| Title-update inspection | On a game with a measured Title ID, find content and inspect one `000B0000` candidate. Try a different title/release and a non-STFS candidate. | Exact package path, hash and header IDs appear. Title/Media ID assessment reflects header fields. Invalid packages fail. No active/compatible claim or activation occurs. |
| Content placement | Select a local mod/trainer file, preview a missing folder, an existing filename and a file larger than reported free space. | Exact destination, folder state, conflict and space state appear. No folder/file changes or activation occur. |
| Quick Find and phone menu | Search by name, Title ID and path using Ctrl+K or Find. Repeat on phone with Menu, select a result and rotate screen. | Saved install opens in Games, menu closes after navigation, controls fit. Results from a previous console do not return after reconnect. |

Record PASS, FAIL or NOT TESTED for each check, with safe reproduction steps and
no keys, serials or account IDs.

## Evidence recorded

- Maintainer confirmed: telemetry, storage browsing, application launches, capacity.
- Maintainer confirmed: 404,910-byte HDD upload/download round trip. Both completed with SHA-256 `1eb7064fa4fca75a8ac7ef50fdb3674b43a7d751031a4c91c4df909e4d29900c`.
- Host checks: 127 Python tests and 36 JavaScript tests passed, plus JavaScript syntax checks. Tests use synthetic adapters/DOM fixtures, not an Xbox.
- Source inspection confirmed the community archive metadata/cover paths. This does not establish network or artwork-rendering success on the user's PC.
- Windows PowerShell/COM, real browser rendering, phone layout and additional console compatibility remain unverified for this update.

## Screenshot evidence — October 5

- Folder and XEX favorites display; recent launch shows Title ID confirmation (exact executable remains unconfirmed). Restart persistence/removal still require testing.
- Title ID 415608C3 successfully displays Black Ops II metadata and cover artwork.
- Diagnostic 8 and the user's UI confirm XBDM inventory: 13 entries, 0 rejected. COM still reports one empty module name; fallback supplies the inventory.
- User exported two BO2 candidate JSON files; both passed schema and derived-ID checks. These remain unreviewed candidates, not verified baselines.

## Trial 3 — game-mode labels

Shortcuts and XEX favorites now store an explicit Campaign, Multiplayer, Zombies, Other or Unspecified label. Existing databases migrate with Unspecified; no mode is inferred from filenames. Labels do not affect launch validation or candidate provenance.

Hardware check pending: select each available COD XEX, save a shortcut and favorite with a mode, edit the mode, restart the bridge and confirm labels persist. Confirm existing entries remain present and launches still require inspection.


## Run on your Windows PC and Xbox

Historical Trial 6 instructions used `update-local.ps1`. For current beta builds, extract the newer archive into a new folder, copy `.local`, restart, and hard-refresh. The automatic updater is disabled because it fetched `main.zip` without a beta version check.

Use disposable test files/folders for transfer failure cases. No bulk deletion or overwrite is needed. Record each item as PASS, FAIL or NOT TESTED.

| Check | Steps | Expected result |
|---|---|---|
| Transfer layout/picker | Open File transfer → Browse console files; select HDD/USB, open folders, search, use breadcrumbs/Up, choose a file. | Separate desktop cards; folders first, A–Z within groups; selected file fills download path; upload destination unchanged. |
| Round trip | Upload then download empty, 1-byte, 64 KiB, 64 KiB + 1 byte and a larger disposable file on each available HDD/USB root. | Content and SHA-256 match. Maximum supported file size is 128 MiB; larger files must be refused. |
| Existing destination | Upload using a filename already present, including different capitalization. | Refused; existing file unchanged. |
| Library resync and cleanup | Scan / resync one root, then preview Remove unread games. Decline once, then confirm; rescan afterward. | Preview matches removed local unread game entries; validated games and homebrew remain; no console file is deleted; rescan may rediscover removed files. |
| Stream360 connection | Put both vendor files at `USB0:\` root, set root INI `PC_IP` to this PC's LAN IPv4, connect Neighborhood, start the Live viewer receiver, then manually load that root XEX while a game runs. | State moves Listening → Console connected → Receiving console packets; real video-frame count rises. The prior subfolder XEX trial did not connect despite a correct root INI and loaded module. Wrong IP stays unconnected. Do not infer browser video from packet counts. |
| JRPC2 module control | After the console finishes rebooting, refresh Plugin workspace. Inspect the exact `Xbox360Stream.xex` path on a discovered root. Start the receiver, press Load module, and check the live inventory. Prepare unload and wait for `SAFE_TO_UNLOAD`, then press Unload 360Stream. | Probe reports load/unload available; measured SHA-256 matches the chosen file; loaded name appears once; success/failure/unload toasts report the action; unload removes it and stops the receiver. A failed or still-loaded result is not success. Do not alter the module load count in memory. |
| Inspected-file unload and terminal status | With console fully booted and a disposable module loaded through Nebulah, open Plugins. Use Unload on its exact inspected-file card, then repeat from inventory after a fresh load. Keep the console running throughout each attempt. | Only the matching loaded path offers Unload. The module disappears from live inventory, and the bridge terminal prints `MODULE_UNLOADED group=plugins module=<name>`. A confirmed load prints `MODULE_LOADED group=plugins module=<name>`. If the console reboots or the call is unconfirmed, record the phase/status and do not count the module's absence as an unload success. |

October 7 Myten trial: after the earlier reboot-overlap attempt, a fresh `HDD:\Myten_VIP.xex` load succeeded with SHA-256 `d98892d94f520bcd835f669bc2274e9310e437141529ceb2b3c197fc57bc5f60`. The terminal printed `MODULE_LOADED group=plugins module=Myten_VIP.xex`, and the exact inspected-file card offered Unload. One unload returned `module-inventory`, `module_status=0x00000000`; the module remained listed after five seconds and a manual refresh while the console stayed online. This is not an unload success. The next bridge run will mark such a module as unload-uncertain and hide repeat controls. A cold reboot was accepted, Neighborhood reconnected, and the module was absent. Its XEX bytes may change between runs; inspect the current bytes before another load.
| USB module path alias | Before any new load, check that `Xbox360Stream.xex` is absent from live module inventory. Inspect the selected `Usb0:` XEX, load once, and record the response's runtime path or error report's Module path mode and module status. | `verified-usb-alias` means `Usb:` matched selected bytes and was the only path sent to JRPC. `selected-path` means the alias was unavailable/different. The module appears once; receiver connection and frames are checked separately. Do not retry an uncertain load. |
| Console notification | Console tab → Send to Xbox with a short ASCII message while JRPC2 is loaded. Watch the Xbox screen. | The bridge reports command acceptance, and the message visibly appears on the console. If accepted without display, record the game/dashboard and console settings; do not treat the reply as visual proof. |
| Nebulah manager route | Build the local manager XEX, upload it to a discovered root, inspect the actual bytes, and load it through Neighborhood. Select the companion route and load a disposable plugin with a distinct base address. Unload it once from its inspected card, refresh inventory, then reconnect the browser and repeat the manager state check. | The manager probe reports protocol 2 and 32 tracking slots. The child appears once, then disappears after manager unload; a second unload is refused. The manager itself remains loaded until cold reboot. A module that stays listed is release-uncertain and must not be unloaded again. |

October 8 manager trial: `NebulahCompanion-15d0863a.xex` (SHA-256 `15d0863a19019798bee6517cb692661f0dd244c5b96cfde73c340a3871bee048`) and disposable `NebulahManagedProbe3.xex` (SHA-256 `27750f090ab58410a31ede7f25acf889d3f89d4ac3e35f7be55d8351946a978a`) were uploaded with full-byte readback. JRPC2 manager probe passed. The child loaded through the manager, its managed state was `managed`, and one unload removed it from XBDM inventory. Chrome on the temporary bridge also loaded and unloaded the same child through the selected manager route, with the card returning to Not loaded. The separate system-DLL fixture without a load-count adjustment remained pinned after one unload; the current manager adjusts the pinned count only for its own verified handle. This trial does not establish safe unloading for arbitrary third-party plugins or all console setups.

October 8 nested-path follow-up: `NebulahCompanion-d80d7a8d.xex` (SHA-256 `d80d7a8d77a712251c2d0e566f9b550f62e717ff1af3dd108759b77588496772`) loaded after a cold reboot. The same disposable child bytes were placed at `HDD:\Content\Nebulah Probe4.xex`; the manager loaded that nested path and spaced name, then one unload removed it from XBDM inventory. Full-byte inspection verified the test file before deletion. The test exposed a separate partial-file cleanup bug: the wrapper had no `FileInfo.Delete()` method. The bridge now calls the SDK `DeleteFile` method, and the exact disposable file was removed and confirmed absent.

October 8 concurrency follow-up: two disposable system DLLs at `0x90200000` and `0x90300000` were uploaded with readback, loaded through the manager together, and both appeared in XBDM inventory with `managed` state. Each unloaded once and disappeared. Both exact test files were then deleted. This proves two concurrent loads on this console, not all 32 slots or safe cleanup of third-party plugins.

October 8 Myten follow-up: COD4 multiplayer was running as Title ID `415607E6` and `default_mp.xex`. `USB0:\Menus\Myten_V1.2.xex` measured SHA-256 `6f2f972a73a6e04251f6875041f43a2104da907c48c4227d37eed2193a8a43cb`. The manager loaded it through a byte-verified `Usb:` alias, then one managed unload removed it while COD4 remained responsive. The maintainer saw no COD4 menu. The [Myten product list](https://myten.menu/) lists the free v1.2 games without COD4, so this is a functional failure for that combination, not evidence that the manager failed to map the module. The inspected-file card incorrectly called the byte-verified alias another path, and its “Check managed unload” button performed the unload; both UI issues were fixed locally.

`HDD:\Myten_VIP.xex` measured SHA-256 `d98892d94f520bcd835f669bc2274e9310e437141529ceb2b3c197fc57bc5f60`. The manager loaded it while COD4 ran; XBDM listed it and the Xbox visibly showed “Myten V1.5 VIP Loaded.” The maintainer dismissed that popup but did not see the COD4 menu. One managed unload removed the module, and COD4 stayed responsive. After a warm return to dashboard, the manager loaded VIP before the game; a freshly inspected `USB0:\Games\Call of Duty 4 Modern Warfare\default_mp.xex` (SHA-256 `9aae8db5b38f0b394f9052d1ee9c8b1f18038ff86fc5f4110f173f66043a0cc6`) launched through a single-use ticket. COD4 reached Title ID `415607E6`, and VIP remained `managed` and listed. The maintainer entered a private match and still saw no menu. A second managed unload returned `unloaded`. The [vendor VIP list](https://myten.menu/VIPGames.html) includes COD4, but module presence and a load popup do not prove its features work with this game build.

External stealth-loader trial on October 8: Myten VIP was present on the dashboard before COD4 launch, then the console froze during game startup and Neighborhood stopped responding. The maintainer restarted the console; the next complete inventory did not list the plugin. This does not establish whether the plugin, loader, COD4 build, or concurrent polling caused the freeze.

Black Ops II external-loader trial on October 8: loading `matrixmods.xex` while the game was already running was reported nonfunctional. After a console restart, loading it on the dashboard before Black Ops II reached Title ID `415608C3` and showed a loaded popup. In a private match, Chrome screen capture showed a 1280 ? 720 Black Ops II frame with the Matrix Main Menu overlay and submenu entries. This establishes working pregame loading for that external loader and plugin on this console, not compatibility for Nebulah or other games.

MatrixMods managed-unload follow-up on October 8: a warm return to the dashboard left the externally loaded `matrixmods.xex` listed, so title exit alone did not release it. One cold reboot cleared that external load. Nebulah loaded the inspected `HDD:\MatrixMods.xex` (270,336 bytes; SHA-256 `3f7a013e798cf0d42f18170af7625f969a47875fec1c26b253d2bda2405ba0f4`; registry status `unknown`) through `NebulahCompanion-d80d7a8d.xex` (SHA-256 `d80d7a8d77a712251c2d0e566f9b550f62e717ff1af3dd108759b77588496772`). The manager reported `managed`. A separately validated Black Ops II `default_mp.xex` launched through a single-use title ticket and reached Title ID `415608C3`; the maintainer opened the MatrixMods menu on the multiplayer screen without entering a private match. After a warm return to dashboard, one manager-owned unload returned `unloaded`; a complete XBDM inventory showed `matrixmods.xex` removed, while the manager and dashboard remained responsive. Fresh inspection of the same bytes followed by a manager load restored `managed` and the module appeared again without a cold reboot. This proves one unload/reload cycle for a module Nebulah loaded on this console. It does not prove in-game unload, safe cleanup of every hook or thread, or unloading a module owned by another loader. The [ModuleLoader source](https://github.com/ClementDreptin/ModuleLoader) also adjusts a module's pinned load count and calls `XexUnloadImage`; that implementation is not evidence that forced release of unrelated third-party plugins is safe.
| RTE / RTM title inspector | Restart the bridge, run a game, open RTE / RTM on PC and phone, refresh title, use module start, read 4 then 32 bytes, and enable watch briefly. Leave the page, switch or exit the title, and disconnect. | The title/module match the running game. Reads stay within the module. Watch updates only while visible and stops on title change, navigation or disconnect. No bytes appear in Activity or persisted data. Record errors without sharing the raw bytes. A direct four-byte XBDM read passed; browser and phone checks remain pending. |
| Running-title XEX build report | With a COD title running, open RTE / RTM, refresh the title, expand **On-disk XEX build**, and press **Measure XEX file**. Retry with a title switch during inspection and with an inaccessible process-reported path. | A discovered-root XEX reports actual-byte SHA-256, size, Media ID and versions only when its Title ID matches the title before and after transfer. Other cases fail closed. Record only sanitized result. The report identifies the on-disk XEX, not loaded code or the active title update. Direct COD4 hardware measurement passed October 8; Chrome retest after bridge restart and title-switch/inaccessible-path trials remain open. |
| RTE reversible four-byte write | In an isolated hardware trial, choose an independently verified disposable address and record its original bytes and exact title/build. Use the gated preview/apply flow, inspect the read-back, then confirm the returned single-use rollback ticket within 60 seconds. Retry the original ticket and test a title or executable-path change before applying another disposable edit. | The changed four bytes read back exactly, rollback restores the original bytes, both tickets reject replay, and a changed title or path sends no write. Any uncertain write requires a fresh manual read. Public-beta routes stay paused until this trial passes. Host tests pass; hardware trial pending. |
| Duplicate module protection | With a module name already in the live XBDM inventory, inspect that XEX and open Plugins. | The card shows that the name is listed and offers no Load button. A stale client request receives NB-M04; no second JRPC2 load is sent. A module that appears only after an unconfirmed load reply yields NB-M05. |
| DashLaunch active INI | In Console, press Check active file. Compare the active root with DashLaunch's own UI. If two root copies exist, choose one inactive copy and confirm the runtime switch. Refresh before and after reboot. | The picker lists no copies until DashLaunch 3.21's selector and active file verify. A runtime switch reports success only after the selector and SHA-256 match the choice. Plugins already loaded stay loaded. A reboot may restore another root through boot priority. A real switch has not yet been tested on console. |

October 6 trial: Black Ops II multiplayer was running and `USB0:\Xbox360Stream.xex` measured SHA-256 `f9ca633356554a0d5f8c2fd5a027ca075d5ac6db91dae6fc5b3c4527c59374fb`. The JRPC2 probe passed. Load returned NB-M02 / HRESULT `0x80131501`, but the next XBDM inventory listed the module. The PC receiver remained listening with zero frames and no console TCP connection. The vendor INI IP was confirmed correct. No second load or unsafe unload was attempted. Retest after a reboot with the longer module command timeout; check both inventory and actual frames before accepting the result.

October 6 read-only follow-up: DashLaunch 3.21's exported selector was `3`, corresponding to `HDD:\` in its source; the discovered active file was `HDD:\launch.ini` (12,727 bytes). Only one root copy was listed, so no runtime switch was attempted. A later module load report showed `0xC0000018` (`STATUS_CONFLICTING_ADDRESSES`); a read-only module-range check found `Xbox360Stream.xex` itself at `0x91D00000` with size `0x48000`. This does not establish whether the module was present before that failed call. No further load or unload was sent.

The web app then sent one warm reboot that the user confirmed on the console. Neighborhood reconnected, and XBDM still listed `Xbox360Stream.xex`; this setup's warm reboot did not clear the module. The user reports it is not configured to auto-load. Black Ops II multiplayer is running again, and the restarted receiver is listening with zero frames. Avoid a duplicate load while the module remains listed. A clean load trial needs the module unloaded or a cold reboot that clears it.
Clean follow-up trial: a cold reboot cleared the module; Black Ops II multiplayer was relaunched through an inspected title ticket. JRPC2 load of inspected `USB0:\Xbox360Stream.xex` failed at `module-result` with `0xC0000034` (`STATUS_OBJECT_NAME_NOT_FOUND`), and the module did not appear. The identical SHA-256 at `Hdd:\360stream\Xbox360Stream.xex` loaded and appeared in XBDM inventory. The receiver on this PC's TCP 36000 stayed listening with zero frames and no console connection; the USB0 and HDD INI `PC_IP` fields matched this PC. Another cold reboot cleared the module, then a fresh manual USB0 root load through the on-console stealth loader appeared in XBDM inventory. It too sent no TCP connection or frames. The USB0 INI matched the local vendor INI byte for byte, and the XEX SHA-256 still matched. Do not mark the viewer working. Next hardware check: capture TCP 36000 during a fresh module load to distinguish no console SYN, wrong source address, or PC-side drop. Do not unload a connected stream before `SAFE_TO_UNLOAD`.

| Stream360 safe unload | While connected, press Prepare module unload, wait for `SAFE_TO_UNLOAD`, then unload once. Refresh the module inventory. | The direct unload must remove the module from XBDM. If status is `0x00000000` but it remains listed, do not repeat. Cold reboot can clear the runtime module; verify its absence afterward. |

October 7 unload trial: Live viewer received frames and then `SAFE_TO_UNLOAD`. One JRPC2 unload returned status `0x00000000`, but XBDM still listed `Xbox360Stream.xex` after the confirmation window. This is **not** a confirmed direct unload. Warm reboot left it listed. Active `HDD:\launch.ini` did not contain a Stream360 boot slot. Cold reboot removed the module; the inspected USB0 card then showed Not loaded. The app now blocks another unload call after this uncertain outcome and offers the existing in-app cold-reboot confirmation as a fallback.
| Batched XEX scan | Time the same root scan before and after restarting the updated bridge. Include a root with several sibling folders and one unavailable folder if present. | Folder count, XEX results and unavailable count remain accurate; scan should spend less time starting Neighborhood sessions. Cancel still stops after the active batch of at most eight folders. |
| Automatic game metadata | With online lookup checked, identify an unread game with a valid Title ID. Repeat while offline, then uncheck lookup and identify another game. | Name/cover fetch is attempted once per uncached Title ID and cached for later use; offline or unchecked lookup makes no external request; artwork does not imply trust. |
| Upload filename compatibility | Upload a disposable PDF named `Screenshot 2025-10-11 at 3.38.24 PM.pdf` to a discovered root. Check the proposed destination, confirm, download that new file, and compare SHA-256. Repeat and decline the name change; try again with the proposed destination already present. | Proposed name is `Screenshot_2025-10-11_a5c19a.pdf`. Confirmed upload round trips with matching bytes; decline sends no file; existing destination is refused. The older long-named console file is not renamed by this trial. |
| Cancellation | Cancel during PC staging, then in a separate attempt after sending begins. | No final filename appears after cancellation is accepted. Cancellation waits for the current operation; any remote partial is reported and retained. If final rename already completed, success may win the race. |
| Disconnect/reconnect | Disconnect the console during a disposable transfer or browse; reconnect and retry. | Clear failure; no false success or wrong file. Old transfer IDs cannot continue after reconnect. |
| Favorites | Favorite a folder and file; favorite the same path again; open Overview; restart bridge and reconnect. | Entries persist without duplicates; folder opens; XEX goes through inspection before launch; Remove only removes the favorite. |
| Recent launches | Launch known-good homebrew; refresh status; open Overview. | Recent item appears with acceptance/confirmation status. Confirmation does not change its original launch time. |
| Profiles | Save explicit targets for two consoles if available; switch between them. | Favorites, recent launches, shortcuts and scanned library remain separate. Default target/name/IP aliases are not automatically unified. |
| Library scan | Save a game shortcut; shallow-scan a folder with known XEX files, cancel another scan, restart. | Discovered paths are correct; cancellation stops additional steps; saved entries survive restart and remain discovery-only. |
| Title and cover | In Game preview, read an XEX then explicitly choose online title lookup. Reopen the same title. Also try an unknown Title ID. | Title/artwork appear when available; cache is labeled; missing data is explained; no trust badge turns green because of metadata. |
| Plugin inventory | Open Plugins while connected; compare module names with your known setup. Retry after disconnecting. | Loaded modules are alphabetized and marked as observations; failure is unavailable, not a successful empty scan. User registrations remain not loaded. |
| Baseline export | Games → Game preview → Read metadata & verify → enter title/provenance → Generate candidate JSON → copy/download. | Filename, IDs, versions, hash and size match the inspected snapshot; state remains candidate, unmodified remains false, no review evidence is invented, catalog unchanged. |
| Stale baseline | Edit title/provenance, close preview, or reconnect after generating a candidate. | Stale export is cleared; fresh inspection required after reconnect. |
| Launch refusal | Inspect a known plugin or invalid test XEX; let a launch ticket expire; change a test file after inspection. | Plugin/invalid/expired/changed-file attempts are refused. Normal validated homebrew launch still works. |
| Alerts | Temporarily set a threshold below a current reading, then restore it. | In-app alert triggers and clears appropriately; no overheating test needed. |
| Optional private display | Only if testing this feature: cancel consent first; separately confirm, then close/navigate away/wait 60 seconds. | Cancel causes no read; display clears; no value appears in status/logs/exports. Do not send the value in a test report. |
| PC/phone | Repeat connection, picker, baseline copy/download and a small transfer on a phone on the same trusted LAN. | Controls fit and work; clipboard fallback works if automatic copying is unavailable. |

For baseline comparison, a read-only local hash check is `Get-FileHash -Algorithm SHA256 -LiteralPath "C:\path\file.bin"`.

## Report template

- Commit / UI label:
- Windows / Python / PowerShell architecture:
- Browser / PC or phone:
- Console board and relevant plugin versions (no identifiers or keys):
- Check name: PASS / FAIL / NOT TESTED
- Expected / actual:
- File size and storage root, if applicable:
- Exact safe error and reproduction steps:

Stable-release gate: complete the pending hardware/browser rows, resolve data-loss, wrong-target and privacy failures, then repeat the core flows with independent testers on additional Windows/console setups. Automated tests alone cannot satisfy that gate.

## Local console-control trial

- Connect while the console is booting. Confirm no Link toast appears during `lhelper.xex`; after `dash.xex` stays visible for five seconds, confirm one toast appears. Reconnect to the same target and watch ten-second polls: neither should repeat it. A new bridge process may attempt one new toast.
- With no console connected, confirm Warm reboot, Cold reboot and Shut down are disabled. Cancel each browser confirmation and verify no command runs.
- After transfers finish, confirm one warm reboot. Check that the console restarts, the app requires reconnecting, and saved data remains available.
- Confirm one cold reboot, then reconnect and check the same behavior. “Cold reboot” restarts a running console; it cannot power on an off console.
- Confirm shutdown only when JRPC2 is loaded. Check the console powers off and the app requires reconnecting. A lost response is uncertain; inspect the console before any retry.
- Start a transfer and confirm power commands are rejected until it finishes or is cancelled. These are hardware checks; host tests alone do not prove console behavior.


## Trial 4 — local JSON and console persistence

- After opening Games and pulling title data, inspect `.local/game-data.json` on the Windows PC. Confirm existing shortcuts, favorites, modes, title/cover data and saved console profiles appear.
- Generate a candidate and confirm it persists under `candidates`, with `state: candidate` and `unmodified: false`.
- Restart the bridge and refresh the browser: the connection target should be blank for Neighborhood's default, while cached profiles appear before loading profiles. Within the same-console grace, the paired browser should resume; after it expires, pair again. Confirm saved data remains available.
- Change consoles within the paired page: the browser session should work without token re-entry. Each target retains separate game entries.
- This JSON is a generated snapshot; manual JSON edits are not imported. Host tests cover restart/migration, atomic replacement failure and offline browser restoration. Windows/console acceptance pending.


## Trial 5 — refresh and bridge-lifetime pairing

- Pair once, then refresh: current console status returns without pairing again or reconnecting the adapter.
- Leave the page untouched for more than 300 seconds, including while hidden: browser stays paired when reopened.
- Sign out in one browser: its cookie stops working and other paired browsers stay connected.
- Restart the LAN bridge and reconnect the same explicit console target within
  180 seconds: the old browser cookie resumes without a PIN. A different target,
  expired handoff or logout must reject it.
- Server tests cover cookie resume, logout, same-target grace and wrong-target
  refusal. Browser fixtures cover retry and sign-out clearing. The maintainer
  confirmed automatic same-console phone reconnection on the second live bridge
  restart on October 7. Wrong-target and grace-expiry rejection remain host-only.


## Trial 6 — compact cover cards

- With one shortcut and then 3–4 shortcuts, confirm cards retain the same width; verify narrow-phone wrapping.
- Use Get cover art on an XEX shortcut. Confirm it replaces XBOX 360 and returns after page refresh and bridge restart.
- Missing artwork must report unavailable without changing launch verification. The lookup sends only the inspected Title ID to the community archive.
- Host tests cover target isolation, inspected title lookup, persistent association, local cached rendering and no launch ticket issuance. Real browser layout and Windows console trial pending.

## DashLaunch boot plugin slot trial

- With the console online, open Console and choose **Check active file**. Confirm the active root and all five paths match the exact `launch.ini` shown in Neighborhood. A loaded module name should be labeled only as a filename observation.
- Leave all slots unchanged. **Review plugin changes** must stay disabled. Add a known DLL/plugin XEX to an empty slot using **Browse XEX**. The preview must show old and new paths, actual-byte SHA-256 and registry status; no file write occurs before **Save plugin slots**.
- Cancel once, then preview again and confirm. Verify Neighborhood shows the new active `launch.ini`, unchanged unrelated settings, and a unique `.bak` file with the exact prior bytes. Refresh the page: the configured slot should match. The currently loaded module list must not change due to this save.
- Reboot only after reviewing the saved file and backup. Confirm DashLaunch selects the expected root copy and that the configured plugin actually loads. A successful host save alone does not prove boot compatibility.
- Trial a stale preview or changed active file: save must refuse the write. If a save reports failed or uncertain, inspect the active file and `.new`/`.bak` recovery paths in Neighborhood before retrying or rebooting.
- Repeat the five-slot view on phone portrait and landscape. No hardware write or reboot trial has been completed by automated tests.

