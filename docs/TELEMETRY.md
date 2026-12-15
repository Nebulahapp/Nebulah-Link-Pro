# Console status protocol mapping

The bridge queries the connected console on demand. No sample values, Dash test
reports, fixed hardware addresses or remembered setup labels fill missing fields.
A successful Neighborhood storage connection does not establish JRPC support.

## Read-only tags

| UI / JSON field | Source | Decode |
| --- | --- | --- |
| Console class / `type` | XDevkit `ConsoleType` | Known enum values 0/1/2: development/test/reviewer kit; this is the debug monitor's class, not motherboard or retail/hack detection |
| Kernel build / `kernel` | JRPC `consolefeatures` type 13 | Decimal build, e.g. synthetic `17559`; never parse as hexadecimal |
| CPU, GPU, eDRAM, board temperatures | JRPC type 15, integer sensor argument 0–3 | Hex integer degrees Celsius; reject zero and >125 |
| Current title ID | JRPC type 16 | Hex uint32 formatted as eight uppercase digits |
| Motherboard / `motherboard` | JRPC type 17 | Known board-name allowlist; independent of console class |
| Running executable | XDevkit `RunningProcessInfo.ProgramName`; fallback XBDM `xbeinfo running` | Extract only the `name` field; drain the 202 multiline response |
| Storage roots | XDevkit `Drives` | Discover each status request; no assumed HDD/USB assignment |

JRPC zero-argument envelope: `params="A\0\A\0\"`.
Temperature envelope: `params="A\0\A\1\1\<sensor>\"`; the extra `1` is the
integer argument type and must not be removed. The default command connection
uses `OpenConnection(null)`, matching the reference client.

The old adapter could skip all plugin queries if an optional timeout setter
threw. Timeout setters are now guarded before status acquisition. Kernel was
previously read through an unsupported/unverified `KernelVersion` COM property;
it now uses JRPC's explicit decimal response. Optional failures are reported per
field instead of silently discarded. These are source-verified fixes, not proof
of the particular failure on any untested console.

`telemetry_fields` contains only fixed state/source codes. The UI's **Console
reading details** distinguishes a channel-open failure, command failure,
rejection, unrecognized reply, out-of-range value, and success. It does not echo
raw console replies or COM exception messages. A failed sensor does not erase
other successful readings. CPU keys remain a separate explicit-consent action;
status never queries keys, keyvaults, serials or account identifiers.

## References reviewed

Protocol behavior was cross-checked against these primary source snapshots;
no SDK files or third-party implementation code is bundled:

- [XboxChef/JRPC](https://github.com/XboxChef/JRPC/blob/5ec0a65e390b54ef1c1bf34024fcd8552fb6e405/JRPC_Client/JRPC.cs):
  `Connect`, `GetKernalVersion`, `GetTemperature`, `XamGetCurrentTitleId`,
  `ConsoleType`; sensor enum and wire types.
- [XboxChef/XDCKIT RPC](https://github.com/XboxChef/XDCKIT/blob/4160050a908759c7dfa7300cda980899ab49b768/Helpers/XboxRpc.cs):
  independent decimal kernel and hexadecimal temperature mapping.
- [XDCKIT XBDM features](https://github.com/XboxChef/XDCKIT/blob/4160050a908759c7dfa7300cda980899ab49b768/Console/XboxConsole.Features.cs):
  `GetXbeInfo`, multiline `name` response.
- Nebulah Dash development source was also reviewed (`XexMetadata.h`,
  `Xbox360Platform.cpp`, hardware compatibility notes, revision 24). Its metadata
  distinguishes title ID, media ID, version/base version and disc fields, matching
  our existing game-inspection model. Its native diagnostic observations are not
  a remote telemetry endpoint and are not used as live readings. No private Dash
  reports or implementation files are copied into this public companion repo.

## Verification

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests/telemetry.tests.ps1
python -m unittest discover -s tests -v
node --test tests/*.test.cjs
node --check dist/app.js
```

The PowerShell fixtures exercise exact commands, hexadecimal/decimal distinction,
multiline consumption, partial failures, malformed replies, channel cleanup and
privacy. They do not emulate Windows COM marshalling or validate Xbox hardware.

On Windows, restart the updated bridge, hard-refresh the browser, and connect.
Check all four sensors, kernel build, motherboard and running executable against
a trusted console screen. Switch titles and check the next refresh. If a field
fails, report only its label/source/result from Console reading details. Keep
hardware acceptance pending until these checks pass.

## JRPC2 and XRPC compatibility (adapter 2)

JRPC2 uses the existing `consolefeatures ver=2` interface. XRPC's public client
uses debugger/memory RPC instead; changing the command prefix to `xrpc` would
not make the JRPC sensor commands work. The app does not inject an XRPC call stub
or force debugger ownership to obtain status. XRPC RPC sensor reads remain
unimplemented. Users may keep XRPC loaded alongside a responding JRPC2 handler.

Known loaded module filenames (`jrpc.xex`, `jrpc2.xex`, `xrpc.xex`) are projected
into `plugin_support`; all other names are discarded. Detection failure and
renamed plugins remain unknown. A module's presence does not prove protocol
support. Successful field reads determine `responding`; rejected/unusable
commands remain explicit. Native XBDM `systeminfo` provides allowlisted `Krnl`
and `System` fallbacks independently of JRPC2. Other systeminfo fields are never
forwarded. A fresh command channel isolates these reads from failed plugin
replies. Running executable lookup remains a separate XBDM fallback.

**Explain missing readings** opens a copyable report containing adapter version,
fixed compatibility text and field/source/state results. It excludes module
inventories, executable paths, raw replies, keys, serials and exception text.
Windows method binding failures are distinguished from plugin rejections;
XBDM HRESULT 0x82DA0007 is classified as command rejection. No plugin/configuration
changes are made automatically.

Additional primary references reviewed:

- [py-xbdm JRPC2 methods](https://github.com/XeCrippy/py-xbdm/blob/72f308f7f475cf3aa3c1d7690a26dab53888d855/py_xbdm/client.py):
  JRPC2 kernel and motherboard `consolefeatures` commands.
- [XRPC client](https://github.com/XboxChef/XRPC/blob/d16ae9b7d4407ddf751fe04f8346f11268925304/XRPCLib/XRPC.cs):
  debugger connection and memory-based `SystemCall` mechanism. No code, SDK
  declarations, fixed addresses or binaries from this repository are bundled.

Fixtures cover XRPC-only rejection with XBDM fallback, JRPC2/XRPC coexistence,
a loaded JRPC2 module whose handler rejects commands, and report redaction.
Windows COM and console acceptance still require live testing.

## Storage discovery correction (adapter 3)

`IXboxConsole.Drives` is a BSTR containing semicolon-separated drive names.
The earlier adapter treated this as one collection item; the bridge's root
validator then dropped the combined string. This could show Connected with an
empty root selector and reject Browse with an empty path. Split the SDK string,
normalize each root separately, and deduplicate without assuming HDD/USB names.
Both PowerShell and the bridge handle the format, including older adapter output
containing the combined string inside a list. Invalid paths remain excluded.

The source contract was checked against XDCKIT's `Interop/XDevkit.XboxConsoleClass.cs`
`Drives` getter at the snapshot referenced above. Tests now use the actual BSTR
shape, not only pre-normalized fake lists. This storage defect does not establish
the cause of missing temperature replies.

**Reading details** in the persistent status bar opens the safe report from any
tab. It includes adapter version 3 and the discovered-root count, without names
or paths. Browse is disabled when status returns no roots; empty-path attempts
receive a specific explanation instead of a generic XEX validation error.

## PowerShell COM member binding correction (adapter 4)

User diagnostics established: XboxManager creation and OpenConsole returned a
`System.__ComObject`, but PowerShell raised `MethodNotFound` for OpenConnection.
This happens before any consolefeatures command is sent. Missing module/property
results from that object are not proof that console plugins are absent.

The Windows adapter now compiles the original `bridge/ComDispatch.cs` wrapper
using the installed .NET runtime. It invokes the installed COM server through
`Type.InvokeMember` rather than PowerShell's COM member discovery. Named methods,
property access, collection indexing and ref/out string copyback are explicit.
Empty PowerShell strings for the default handler are normalized to a null BSTR.
Console, file and module projections expose only the fields already used by the
adapter. CPU-key consent and launch-ticket validation stay in the Python bridge.
No SDK binaries, SDK interface definitions or external assemblies are bundled;
no registry, plugin or console configuration changes are made.

Microsoft's [Type.InvokeMember documentation](https://learn.microsoft.com/en-us/dotnet/api/system.type.invokemember?view=netframework-4.8)
describes COM invocation and `ParameterModifier` handling for reference parameters.
Wrapper compilation/initialization failures produce `XDEVKIT_INTERFACE_FAILED`.
Known missing-member/interface failures remain `COM_BINDING_FAILED` in telemetry.

Run the additional managed-fixture test:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests/dispatch.tests.ps1
```

It compiles the actual wrapper and tests ref/out copyback, property access,
indexers, process-record projection, drive parsing, channel cleanup, and preserved
file/launch argument order. This is not a Windows COM integration or console
acceptance test. Update all files together, restart the bridge and hard-refresh;
the browser report now identifies **Telemetry adapter: 4**. Actual installed COM
support and hardware readings still require user verification.

### If adapter 4 still reports COM binding failure

Run the read-only probe from the project root on the Neighborhood PC:

```powershell
& "$env:WINDIR\SysWOW64\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File .\tools\diagnose-neighborhood.ps1
```

It compiles the existing wrapper, checks the configured default without printing
its value, checks the console object's standard Automation and XDevkit console
interface availability, reads only whether the drive list is nonempty, and opens
and closes a command channel. The report contains .NET exception type names and
HRESULTs, never raw exception messages, console identifiers, paths or keys. It
sends no plugin RPC commands and makes no registration/configuration changes.
The `75DD80A9-5A33-42D4-8A39-AB07C9B17CC3` console interface identifier was
cross-checked against the interface metadata in the previously referenced XRPC
archive; no SDK implementation or generated interop binary is distributed.

A failed interface query and a missing dispatch member require different fixes.
Collect this evidence before inferring plugin failure or changing the COM adapter
again. The adapter 4 Windows integration failure remains unresolved until an
actual console reading succeeds; managed fixture passes do not change that.

## Confirmed unknown-name failure (adapter 5)

The user's read-only probe reported success for both the XDevkit console and
Automation interface queries (`0x00000000`). Wrapper compilation also passed in
32-bit Windows PowerShell 5.1. Timeout setters and OpenConnection instead failed
with `0x80020006` (`DISP_E_UNKNOWNNAME`). Adapter 4 still used name-based dispatch,
so bypassing PowerShell alone was insufficient. These results do not establish a
plugin or architecture failure.

Adapter 5 invokes COM using `[DispID=N]`, the numeric invocation form supported
by .NET `Type.InvokeMember`. It verifies the console interface before using the
mapping. Managed fixtures retain named reflection and are explicitly separate
from Windows COM acceptance. The allowlisted numeric mapping is:

| Console member | ID |
| --- | --- |
| ConnectTimeout / ConversationTimeout | 21 / 22 |
| DebugTarget / RunningProcessInfo | 51 / 102 |
| OpenConnection / CloseConnection | 110 / 111 |
| SendTextCommand / ReceiveSocketLine | 112 / 113 |
| Drives / ConsoleType | 120 / 170 |
| DirectoryFiles / GetFileObject | 127 / 140 |
| ReceiveFile / Reboot | 131 / 100 |

Collections use Count 1 and Item 0. File projections use Name 0, Size 3 and
IsDirectory 5. DebugTarget.Modules is 100. A second contract correction reads
module names from `ModuleInfo` (0), then projects only the record's Name, rather
than assuming the module object has a direct Name property.

These IDs were checked against the console/file/module interface metadata in the
XRPC archive pinned above. Only this small interoperability mapping is used;
no generated SDK definitions or binaries are included. Python contract tests
pin IDs, including the existing receive/launch methods. Managed wrapper tests
cover argument order, output strings and ModuleInfo projection. Windows COM
invocation remains a separate user acceptance check.

After updating, both report markers should say 5. If calls still fail, the same
read-only diagnostic command now identifies itself as `Nebulah COM diagnostic:
2 (numeric dispatch)` and reports the HRESULT from this new path.

### Installed metadata probe (diagnostic 3)

User testing of numeric dispatch returned `0x80020003` (`DISP_E_MEMBERNOTFOUND`)
for timeout setters and OpenConnection, despite successful console and Automation
interface queries. Adapter 5 remains unverified/nonworking on that installation.
Do not interpret an accepted interface query as proof that its Automation member
implementation supports the expected calls.

The diagnostic now reads the installed object's standard IDispatch type
information through both its default Automation view and the console IID's
inherited metadata slots. It reports interface names/GUIDs, function counts, and
only the relevant allowlisted member names, IDs, invocation kinds and parameter
counts. It traverses bounded inherited metadata. It never invokes the discovered
members or emits documentation strings, help paths, console identity or property
values. `tools/ComMetadata.cs` uses the standard COM metadata APIs and does not
contain SDK implementation or console-operation declarations.

Microsoft reference: [ITypeInfo.GetFuncDesc](https://learn.microsoft.com/en-us/windows/win32/api/oaidl/nf-oaidl-itypeinfo-getfuncdesc).
This helper compiles in the host test environment; its Windows metadata results
must be collected on the affected PC. The app remains adapter 5. Run the existing
diagnostic command after updating; the report header is now diagnostic 3.

### Confirmed default-interface mismatch (adapter 6 / diagnostic 4)

Diagnostic 3 on the affected Windows PC reports default Automation type
`IXboxDebugTarget` (43CCAFD7-4636-43AA-B468-B7F6EDCA6651), while the explicit
console view reports `IXboxConsole` (75DD80A9-5A33-42D4-8A39-AB07C9B17CC3).
The console view exposes the expected timeout, drive and command members.
Default-dispatch member 110 is the debug target's RunningProcessInfo property,
not the console's OpenConnection method. Numeric IDs alone therefore do not
fix invocation through the wrong interface; an empty Drives result from that
old path is not evidence of empty console storage.

Adapter 6 casts to a minimal ComImport/InterfaceIsIDispatch console contract
and calls that interface directly for all console operations. This selects the
console IID while retaining Automation marshalling and explicit DISPIDs; it
never assumes a partial interface's native vtable layout. Generic reflection
remains for managed fixtures and child objects. Existing output strings,
null connection handler, transfer/launch order, consent and validation gates
remain in place. No licensed SDK assembly or binary is distributed.

Microsoft references: [InterfaceTypeAttribute](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.interopservices.interfacetypeattribute?view=netframework-4.8)
and [interop attributes](https://learn.microsoft.com/en-us/dotnet/standard/native-interop/apply-interop-attributes).

Startup now shows `Explicit IXboxConsole dispatch`; frontend and backend
markers are 6. Diagnostic 4 uses the new binding and prints timeout success
as well as channel success. Python/JavaScript checks and managed PowerShell
fixtures pass. Actual Windows console readings remain pending hardware testing.
Earlier diagnostic/version instructions above are historical.


### Production UI and storage update (adapter 7 / diagnostic 5)

User confirmed adapter 6 connects and displays console information. Storage
browsing remains reported as failing; the screenshot was unavailable and the
specific storage exception has not yet been captured.

Adapter 7 explicitly binds IXboxFiles (DFCF3F84-5394-448D-BCAC-E30AF6C840E1)
and IXboxFile (B9DBC76D-8A06-4EEB-84BD-1AD42F0AFE28), covering Count/Item and
Name/Size/IsDirectory without relying on default Automation interfaces.
If Drives yields no usable roots or throws, a separate read-only Neighborhood
channel sends `drivelist`. The bounded multiline parser accepts only discovered
root names, drains the response and closes the channel. No assumed HDD/USB
roots are granted. The public storage report allowlists source and state;
browsing errors use STORAGE_BROWSE_FAILED with no raw exception text.
Protocol reference: XboxChef/XDCKIT Console/XboxConsole.Features.cs GetDrives,
revision 4160050a908759c7dfa7300cda980899ab49b768 (already pinned above).

Diagnostic 5 reports discovery source/state/count and attempts the first root's
directory listing. It prints only entry count or exception types/HRESULTs,
not names or private information. Storage behavior remains hardware-unverified.

All production demo switches, simulated telemetry, file lists, verification
badges, shortcuts and launches were removed. The sample README screenshot and
unimplemented extension controls were removed too. Synthetic regression fixtures
remain isolated in tests. CPU-key consent and file validation gates remain.


### Dash-informed active discovery (adapter 8)

Reviewed Nebulah-Dash `src/platform/xbox360/StorageDiscovery.cpp`, blob
7c2b4263a697de5115b890aae6ef5b541c639260. Dash probes physical device candidates,
creates title-local Neb* symbolic links, and requires successful root directory
attributes before reporting a volume. These Xbox-native mounting APIs cannot
be called directly from the Windows companion and no Dash source is copied.

The companion's `storage/discover` uses Neighborhood/XBDM-reported aliases and
checks each root's IsDirectory via the explicit file interface. It reads no
file contents or private identifiers, mounts nothing, and never invents drive
letters. Maximum 32 probes, starting no new probe after 12 seconds. Successful
roots replace the active inventory; status polling cannot re-add rejected roots.
Reconnect or explicit rediscovery resets the inventory. Console testing pending.

The shipped HTML/JS have no demo mode. The serving bridge already uses no-store
headers; UI 8, startup production checks and a verified updater help distinguish
an old running checkout from the published app. Windows files cannot be changed
from the cloud session without running the updater on that PC.


### Directory entry normalization (adapter 9)

The Python browse filter previously accepted leaf names only and silently dropped
all entries containing path separators. Full IXboxFile.Name paths would therefore
produce an empty browser even when COM enumeration succeeded. Adapter 9 accepts
leaf names and exact direct-child paths under the requested directory, comparing
that prefix case-insensitively. Paths from other roots, sibling folders, nested
children or traversal segments remain rejected; no arbitrary basename flattening.
Missing/malformed listings and all-rejected listings now report
STORAGE_LIST_INVALID instead of masquerading as empty directories. Listing counts
report received/shown/rejected/truncated without logging entry names. Games also
explains folders containing files but no subfolders or XEX entries.

Diagnostic 6 counts full-path versus other entry shapes without printing names.
The user's exact Windows listing shape remains unconfirmed; regression coverage
reproduces the full-path filtering failure and verifies the normalization fix.

