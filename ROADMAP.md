# Development roadmap

1. **Hardware acceptance:** live Neighborhood COM connection, status, drive enumeration, inspected COD4 XEX read/launch and direct-XBDM root comparison passed on one Windows/console setup. The October 7 repeat comparison matched all nine reported roots. Keep sanitized outcomes only; full release regression still needs remaining hardware rows in the trial checklist.
2. **Discovery integration:** the target-scoped saved inventory and actual XEX Title IDs distinguish 62 live installs (50 games, 4 homebrew, 6 plugins, 2 stealth services); 49 community names and covers are cached locally. Discover labels same-name IGDB results as possible saved installs, never as verified Title ID matches. Aurora's on-console `ContentItems` schema was inspected read-only; identification now fills missing measured game names from a bounded copy of that database without overriding existing metadata. Host fixtures pass. The live library currently has no missing game name to import, so a positive console import remains unverified.
3. **Plugin adapter:** explicit byte-inspected JRPC2 load works on the tested console. Optional Nebulah Companion XEX manager load and one-shot unload passed with a disposable module and with MatrixMods while Black Ops II stayed running. The manager is limited to its own loads. A capability-gated one-shot force release is available only after a failed managed unload; the risk dialog and hardware force path still need an actual failed managed unload to validate. Temporary Companion runtime copies are byte verified and removed after a dashboard-ready reconnect confirms the module is absent. Stream360 delivered COD4 frames through the manager, but did not return SAFE_TO_UNLOAD after prepare, so its managed unload remains unverified. Direct JRPC2 unload remains paused. Companion protocol v4 now supplies browser button pulses without XBDM `autoinput`: Dash, Xbox overlays, and Borderlands 2 menu navigation passed on hardware. Other titles remain unverified. Active DashLaunch slot preview/save is paused until a live write and reboot trial passes. Reviewed installation remains pending.
4. **Core telemetry:** initial temperature and running-title display implemented with optional JRPC reads; hardware validation remains. The browser now records bounded running-title transitions in Session activity. Next: friendly title metadata, supported uptime/memory/free-space figures. No invented values or private identifiers.
5. **RTE workspace:** title-aware bounded XBDM reads and an opt-in four-byte compare/write/read-back flow are implemented locally. Reads passed on one console; edits need a deliberate hardware trial. A read-only `rte/build` route now measures the running title's accessible on-disk XEX and rejects title changes or mismatched Title IDs. Its hash does not identify loaded memory or an active title update. Next: version-aware address maps and reversible trainer presets using reviewed bytes.
6. **Mobile packaging:** retain the API boundary, bridge-lifetime phone PIN and local PC connection; add optional HTTPS, native shell or PWA packaging, reconnect and network discovery. Native packaging does not remove the need for the Windows bridge.
7. **Controller application:** add a dedicated controller page to the local web app. Protocol v4 provides 160 ms digital button pulses; analog sticks, triggers, held inputs, and Guide need console protocol and hardware work before claiming full support. Keep the cold-reboot guard after input use, and publish only controls that pass live Dash and game checks.
8. **Stable release:** signed/versioned host packaging, Windows CI and hardware regression checks before stable promotion.

## Live game changes: shortest implementation course

The requested outcomes are editable Call of Duty rank, Zombies settings and gamerscore. Build one verified operation at a time. No generic offset table, automatic patch on launch, or UI control without a working capability. Public-beta `rte/poke-preview` and `rte/poke-apply` remain paused until the live write trial passes.

The new **Live game editing** tab now displays actual current-title context, checks the COD4 module, measures the on-disk XEX candidate and opens the existing screen-capture view. A direct live console call validated the DashLaunch 3.21 device-path mapping and matched the prior inspected COD4 file hash. The tab presents no write control until a version-bound recipe is reviewed and the write gate passes its hardware trial. The running browser bridge still needs to load the new Python code for a Chrome end-to-end build measurement.

1. **Measure the exact candidate (direct COD4 hardware pass; Chrome retest pending).** The collapsed **On-disk XEX build** control calls `rte/build`. It uses the running Title ID and unique XBDM module, validates the executable path against discovered storage roots, inspects the on-disk XEX, hashes its actual bytes and checks its Title ID. The report includes Media ID and XEX versions. It must say `on-disk-xex-only`: title updates and loaded code can differ. The live `\Device\Mass0\...` path resolved through the versioned DashLaunch map and matched the inspected COD4 file hash. Retest the new browser action after a normal bridge restart, then trial a title switch during transfer and an inaccessible path. Do not use a file hash as proof of the live memory image.
2. **Prove one reversible memory edit on hardware (host preparation complete; hardware pending).** The bounded read and preview now bind Title ID, executable path, module base and size; a verified write issues a 60-second single-use rollback ticket for the original bytes. Host tests cover changed title/path, compare failure, write/read-back and rollback. Use a disposable, independently known four-byte address in one exact title/build. Record pre-read, expected bytes, preview, write result, read-back, rollback and post-rollback bytes. Check title switching and failed reads. The ticket does not prove the loaded build or active title update. Only then remove the existing public-beta write gate for that bounded operation. Keep it separate from plugin/module loading.
3. **Ship the first rank control for one COD title.** Capture the exact XEX, Media ID, active title-update evidence and a reviewed stat address or callable game interface from independent research. Read the current value first. Add a bounded rank or prestige preview, fresh confirmation, write verification and rollback bound to that exact build and title. Start with a title already present in the live library; COD4 has prior read evidence but no reviewed rank map. Do not copy AppNET's mutable service offsets or raw multiplayer command injection.
4. **Ship one Zombies setting for one verified Zombies mode.** Identify the title, executable, update and active mode on hardware. Select one reversible local setting whose valid range and restore behavior are known, then use the same preview/write/read-back/rollback path. Add further settings only after each has its own hardware result. AppNET's visible `z_spawn` form is for Left 4 Dead; its BO1 form switches controls by detecting `zombie` text. Neither establishes a safe COD Zombies setting address.
5. **Build a separate gamerscore workbench.** First research the local profile/achievement format and integrity requirements without reading account identifiers or key material. With fresh consent, back up the selected local profile, show an exact achievement and score delta, write a staged copy, verify it, and provide restore. Never place account identifiers in status, logs or general storage. Do not claim Xbox Live acceptance, cryptographic validity or safe in-place profile editing until those are independently proven on hardware.

Container follow-ups, in dependency order: show active title-update state before any title-specific recipe; match discovered trainer files to exact builds before a capability-gated activation trial; add verified local backup/copy for the Windows USB inventory; then preview owned-media conversion using inspected XEX/ISO metadata. The container's opaque trainers and converter binaries are candidates only. Do not bundle or mark them reviewed without license, actual-byte and hardware evidence.

## Web-App-Container integration

- **RPC Tool:** Nebulah now sends opt-in Discord Rich Presence through the bridge PC's desktop IPC. A local IPC handshake and activity update passed with the supplied public application ID. The N artwork still must be uploaded to that Discord application as `nebulah_n` before its external display can be confirmed. The proprietary RPC Tool executable is not bundled.
- **AppNET:** its peek/poke workflow informed a narrow four-byte RTE edit implementation. Public-beta write routes are paused until live acceptance. Rank/prestige handlers and a BO1 Zombies-mode switch show possible workflows, not reviewed addresses. Its visible `cheats_unlock_all` call is a game command, not evidence of profile gamerscore editing. No AppNET executable or prebuilt game patches are shipped.

Future profile and achievement work is ordered in [docs/PROFILE_ACHIEVEMENTS_FUTURE.md](docs/PROFILE_ACHIEVEMENTS_FUTURE.md). The reference comparison separates virtual JSON edits from actual console profile writes.
- **RustyBox:** IGDB browsing now supports search, genre/theme/mode/age/series/developer/year/score and online/local co-op filters, pages and details. Series and developer are selected from bounded suggestions. A same-name install hint links to Games without granting title identity or trust. The bridge PC has no IGDB credentials, so network behavior still needs a live trial. A separate reviewed download/conversion/import pipeline remains open.
- **X360GameHack2026:** inspect its local toolchain and license before reusing a binary. Next candidate is a local XEX/ISO conversion preview with actual-byte hash and output plan; automatic patching and console upload are not implemented.
- **USB tools:** a read-only Windows disk/volume inventory now reports physically attached USB drives without serial fields. A local Sabrent SSD and its NTFS volume were observed. Next: an explicit backup plan and verified copy flow. RustyBox's Linux format/restore workflow needs a separate Windows disk-identification design and must remain a reviewed operation.

## Local live viewing investigation

360Stream is a candidate for LAN video/audio. The local beta package exposes a
console module and Python PC viewer with an inspectable packet format, but no
license file. Nebulah now has an opt-in TCP receiver and a paired JPEG preview.
The console connection and increasing video-frame counts were observed on
hardware; Chrome displayed JPEG frames. Audio is now an explicit browser control:
the receiver requests vendor PCM only when enabled, returns bounded paired packets,
and the browser plays 8/16-bit stereo through Web Audio. Host socket/browser tests
pass, but sound on the console has not been retested. Raw I420 output remains open.
The vendor safe-unload signal was observed, but direct JRPC2 unload remained listed;
cold reboot cleared the runtime module. Module loading must use the explicit
capability-gated plugin adapter and its documented prepare-unload flow, never a
title-launch ticket. Read-only process/module telemetry can support a separate
debug panel; screenshot polling is a lower-rate, silent fallback. See
[360Stream research](docs/LIVE_VIEWER_RESEARCH.md).

## Games library follow-up

Implemented: target-scoped persistent folder/XEX shortcuts; game detail preview; bounded execution-info extraction; optional curated local artwork; per-file reviewed-baseline badges and launch enforcement; read-only, Title ID-scoped discovery of local trainer, title-update, mod and mod-menu file candidates. Distinct installs with the same displayed title now show a folder or storage-root hint without changing their saved names or identity.

Games now includes a local ISO inspector, informed by the MIT-licensed RustyBox XDVDFS and XEX2 parsers in `Web-App-Container`. The browser reads only four possible volume descriptors, at most 1 MiB of root directory, and at most 64 KiB of `default.xex` to display Title ID, Media ID and disc metadata. It does not upload, save, hash or launch the image. Header results are structural hints, not whole-image integrity or compatibility proof.

Pending hardware and adapter work: automatic Aurora/XboxUnity metadata import, persistent cover indexing, trainer activation, title-update signature/compatibility verification and activation, and title/version-specific GSC applicability and injection. The read-only STFS title-update header now exposes bounded package/title names alongside IDs; those names are untrusted display text. Local file discovery does not establish active state or compatibility. Unimplemented extension controls are excluded from the production UI. Never infer GSC support from `default_mp.xex` alone. Confirm the running title, exact version/TU and reviewed payload before enabling any future extension action. Keep trainer/plugin loading separate from title launching.

## Companion workspace (UI 10)

Implemented: folder search/filtering and breadcrumbs; target-scoped favorites,
recent launches and explicit console profiles; capacity queries; evidence-based
launch tracking; bounded cancellable XEX scanning and persisted discovery index;
automatic Title ID-based title/cover lookup with local cache; configurable temperature alerts;
chunked upload/download with cancellation and SHA-256 checks. Production contains
no simulated console feature paths.

Live direct Bridge/Neighborhood transfer round trips passed for 0, 1, 64 KiB and
64 KiB + 1 byte on HDD and USB, plus 1 MiB on HDD. Empty uploads use a bounded
XBDM create request after Neighborhood COM rejected zero-byte `SendFile` on this
console; normal readback hashing and no-overwrite finalization still apply.
Pending acceptance: phone transfer behavior,
additional Windows/Xbox setups and notification compatibility. Transfers are limited
to 128 MiB and do not resume after reconnect; incomplete remote files are retained
for manual recovery. Trainer/TU/GSC runtime operations remain separate future work.

## Games workspace — Trial 14

Implemented locally: discovered-root dropdown, per-device directory scanning and root-scoped results,
duplicate known-XEX suppression with HDD preference and measured SHA-256/size
deduplication of game launchers,
Games/Plugins/Homebrew/Apps/Emulators plus recognized outside-folder components, an evidence-linked known-component catalogue, actual staged-byte executable
upload inspection and explicit single-use confirmation; shared scan limits and bounded
serial identification of selected launchers, physical install cards that exclude
auxiliary XEXs, automatic eligible community names/covers, persistent
per-location categories/modes/favorites, counted category filters, paged cover/list
views and visible fresh-validated launch actions. Names from folders remain hints.

Trial 14 adds bounded, read-only per-game discovery of locally installed trainer,
mod, mod-menu and title-update file candidates. Aurora active-update state,
package validation and content activation remain future hardware-backed work.

Trial 15 adds root health and saved measured-XEX comparison, bounded structural
STFS title-update inspection, read-only destination/conflict/free-space previews,
Quick Find and phone navigation. These are ready for hardware trials, not stable
acceptance. Install and activation remain separate future work.

Trial 16 adds a one-click phone launcher that binds a selected private PC address,
plus an optional administrator-run firewall helper scoped to Private/LocalSubnet.
Phone reachability and pairing still need an on-device trial.

Trial 17 added a LAN phone link issued by a paired PC session. Trial 18 keeps it
reusable until the bridge closes. The phone
inherits the current Neighborhood connection through its own browser session,
without a manual token or a second console connection. The maintainer confirmed
phone link pairing, game/app launching and storage browsing; remaining Trial 18
mobile checks are pending.

Plugin work started: explicit Neighborhood inspection/capability adapter and saved
DLL/plugin collection, separate from loaded-module observations and registrations.
Local JRPC2 runtime load/unload needs hardware acceptance. Slot management and
reviewed installation remain unavailable.
Next: hardware-trial the read-only previews, then build reviewed content transfer
with no-overwrite handling and verification. Title-update activation needs
signature and applicability proof.
Desktop/phone rendering, Windows COM and real-console acceptance remain pending.
See [Games workspace](docs/GAMES_WORKSPACE.md).

## XeCrippy research directions

The public XeCrippy repositories offer concrete reference designs for a second
local XBDM adapter, protocol capability detection, screenshot capture, bounded
debug events, mobile launch flows and a title-aware RTE workspace. Their code has
not been integrated or hardware-validated in Nebulah. See the [research and
future roadmap](docs/XECRIPPY_RESEARCH.md) for source ranking, licenses,
acceptance gates and deliberately deferred areas.

The [Se7enSins tools review](docs/SE7ENSINS_RESEARCH.md) adds title-aware RTE,
save-workbench, activity-sharing and tool-catalogue leads. Unverified download
states are recorded in the ignored local file `.local/research/SE7ENSINS_UNAVAILABLE_DOWNLOADS.txt`.

