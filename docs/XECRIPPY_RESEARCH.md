# XeCrippy repository review and Nebulah future roadmap

Research snapshot: 2026-10-06. The [XeCrippy GitHub profile](https://github.com/XeCrippy)
lists 15 public repositories. This is a source review and proposal, not an
integration or a claim that any feature works on Nebulah's target console. Keep
the local Windows bridge and responsive PC/phone UI. Do not make the browser
talk directly to the console, bypass title-launch inspection, or merge runtime
module loading into the title-launch route.

## Most useful sources

| Repository | What it demonstrates | Nebulah use |
| --- | --- | --- |
| [srpc_client-csharp](https://github.com/XeCrippy/srpc_client-csharp) | Direct TCP XBDM client, SRPC/JRPC2 detection, bounded file transfer, screenshots, module list/load/unload and debug notifications; includes a fake-console test runner. | Best reference for a separately tested, capability-gated local adapter. Its protocol and error model could explain module failures and avoid XDevkit COM process crashes. GPL-3.0: review distribution implications before reusing code. |
| [py-xbdm](https://github.com/XeCrippy/py-xbdm) | Python XBDM/JRPC operations, framebuffer capture and untile, module control. | Cross-check protocol behavior and prototype read-only screenshot capture in the current Python bridge. README acknowledges known errors and an abandoned version; verify against hardware before relying on it. GPL-3.0. |
| [XeLauncher](https://github.com/XeCrippy/XeLauncher) | Wear OS/Android browse, pin, launch, folder filtering, XEX Title ID/covers, campaign/multiplayer entry labels. | Model a compact phone remote and exact-entry-point UX. Retain Nebulah's server-inspected XEX and single-use ticket gate. GPL-3.0. |
| [MemorySearchV3](https://github.com/XeCrippy/MemorySearchV3) | Search/refine loops over console memory and faster host-side comparisons. | Inform a separate, title-aware RTE research workspace, starting read-only. README reports slow large searches and unreadable regions. No repository license declared in GitHub metadata; no code reuse without review. |
| [xbdm-bridge](https://github.com/XeCrippy/xbdm-bridge) | Outbound TCP relay with expiring one-time pairing token. | A reference only for a future optional remote-PC connection. Its README explicitly says the example lacks authentication, encryption and authorization. It must never be exposed as Nebulah's production remote path. MIT. |
| [srpc_client_cplusplus](https://github.com/XeCrippy/srpc_client_cplusplus) and [srpc_client](https://github.com/XeCrippy/srpc_client) | Native XBDM clients and SDK-independent transport patterns. | Alternative if a compiled local helper proves materially better than PowerShell/COM. Prefer the C# or Python experiments first to keep the build small. Check each artifact's license and included source before reuse. |
| [XSolace](https://github.com/XeCrippy/XSolace) and [SolaceV2](https://github.com/XeCrippy/SolaceV2) | Title-specific trainer/plugin experiments, with Xenia plugin-loader examples in SolaceV2. | Study title attach, version matching and unload concepts. XSolace describes itself as broken/unfinished/outdated; neither is a drop-in production module. No declared repository license in GitHub metadata. |

The other public repositories are narrower: [BioShock Infinite](https://github.com/XeCrippy/BioShock-Infinite-Example), [Splinter Cell](https://github.com/XeCrippy/SplinterCell-DoubleAgent-Example) and [MW3 Spec Ops](https://github.com/XeCrippy/MW3SpecOps) are game-specific research examples; [XSolaceUnlocker](https://github.com/XeCrippy/XSolaceUnlocker) and [Retro360 Lite](https://github.com/XeCrippy/Retro360-Lite-) concern achievement changes and are outside Nebulah's current control/library scope; [XeCrippy.github.io](https://github.com/XeCrippy/XeCrippy.github.io) is the portfolio. Achievement or profile mutation is not needed for the roadmap and should not be bundled into the console control tab.

## Build order and acceptance gates

### 1. Local bridge engine 2.0

Add an optional direct-XBDM adapter behind the existing bridge interface. Keep
Neighborhood COM as a working backend; expose measured capabilities per connected
console: stock XBDM, JRPC2, SRPC, screenshot, debug notifications and module
control. Serialize operations on each XBDM connection. Return exact bounded
protocol statuses to the support report. Never silently retry a write or a
module load after an uncertain reply. Compare read-only drive listing, directory
listing and module inventory against Neighborhood on the same hardware before
considering a fallback. A failed probe must leave the current adapter usable.

### 2. Console observability

Add on-demand framebuffer screenshots with local decode/cache, then a low-rate
preview as a fallback for the experimental 360Stream receiver. Framebuffer polling
may be too slow for real video, so show capture time and frame age. Add a bounded
timeline of title transitions, module-list changes, XBDM errors, transfer state and
stream state. Attribute a loaded module to a file path only when the console or a
verified Nebulah load operation provides that evidence; a basename match alone is
not enough. Save only allowlisted diagnostics, with no private identifiers.

### 3. Versioned mod and plugin workshop

Define a local manifest for each tool: game Title ID, Media ID, version/TU,
launcher XEX SHA-256, payload SHA-256, category, expected module state,
dependencies, conflicts, source and review evidence. Show the installed candidate,
its actual bytes, target game/version and an install plan before any upload. Use
the existing staged-byte checkpoint and no-overwrite transfer. For boot plugins,
preview and back up the verified active `launch.ini`; never guess among copies.
Run-time loading remains an explicit capability-gated adapter. Record the exact
status returned by the load call and confirm the module afterward. Provide a
recovery path for a title restart or console reboot when unload is unsafe.

### 4. Read-only RTE studio, then controlled recipes

Begin with a developer-only read-only memory-region map and bounded value search
for the running title. Support exact-value search, changed/unchanged refinement,
pointer-chain inspection and an exportable local research session. Bound reads,
timeouts and result counts so large scans do not starve transfers or the viewer.
Only after hardware verification, introduce explicit per-title write recipes that
match the running Title ID, version/TU, XEX hash and expected original bytes.
Require an in-page confirmation for each mutation, log the observed result without
private data, and restore original bytes where the operation allows it. No generic
"write any address" web control as the first product feature.

### 5. Living library and preservation workspace

Unify physical XEX installs, GOD packages, ISOs, homebrew, emulators, plugins,
title updates and local addons as typed content with their evidence and storage
location. Distinguish aliases/virtual mounts from physical copies. Add exact
launcher/asset comparison, per-drive health, stale-install review, verified
backup/restore plans and duplicate-space estimates. Keep cleanup preview-only
until the user selects exact files. Titles and artwork remain display metadata;
neither creates a reviewed-build trust entry.

### 6. Phone remote and automation

Use XeLauncher's compact pin/browse/launch ideas for a one-hand phone view:
favorites, precise Campaign/Multiplayer entry choice, current title, console
power, transfers and a frame preview. Add local, explicit automation recipes
for safe sequences such as connect -> verify title -> capture screenshot, or
inspect payload -> transfer -> verify bytes -> stage a boot-slot change. Every
destructive or session-ending step gets its own visible confirmation. A future
remote-access mode must terminate at the user's local PC bridge and require real
transport security and authentication; the sample relay's token alone is not
enough. The LAN phone PIN remains local pairing, not Internet authentication.

### 7. Emulator research lab

Use SolaceV2 only as a lead for a separate Xenia Canary test environment. Keep
emulator plugin compatibility results separate from real-console results and
record the exact emulator build and game version. Successful mock or Xenia tests
must never be reported as hardware compatibility.

## Immediate next research spikes

1. The initial running-title module list and bounded four-byte XBDM read passed
   on the current console. Next capture a drive list and screenshot; compare
   with Neighborhood without changing its launch or transfer code. Benchmark
   timeouts and screenshot decode cost.
2. Build a fake-XBDM protocol fixture covering multiline replies, binary frames,
   pending RPC, cancellation, socket loss and malformed responses. Match the
   current bridge's transfer recovery behavior.
3. Reproduce a failed plugin load with exact inspected bytes, path alias, call
   status and before/after module list. Evaluate direct SRPC/JRPC2 handling only
   when the console advertises it; do not assume another loader's success proves
   Nebulah's route is valid.
4. Specify the title/version/payload manifest and validation report before any
   mod install or RTE write UI is introduced.

