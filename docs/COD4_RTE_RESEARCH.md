# COD4 RTE reference

COD4 is the first title-specific RTE reference because its inspected `default.xex` launched successfully in the hardware trial. That trial observed Title ID `415607E6`, a unique running XEX module at `0x82000000`, and bounded reads. See [TRIAL_CHECKLIST.md](TRIAL_CHECKLIST.md).

The local AppNET source (`Web-App-Container/AppNET/ApparitionNET Studio/GForm129.cs`) selects COD4 with Title ID `415607E6`. Its `GClass85.smethod_1` obtains an encrypted, mutable array of offsets from an external service, then decrypts it at runtime. Other handlers read and write per-player memory. Those offsets cannot be treated as a reviewed, version-specific COD4 map. The decompiled code is a workflow reference only; no AppNET binary, service call or offset has been copied into Nebulah.

The separate **Live game editing** tab now uses the existing read-only `rte/status` route for COD4. It shows the running Title ID and unique mapped XEX module, and clears that result on title change or disconnect. The October 8 Chrome trial launched an inspected COD4 XEX and showed Title ID `415607E6`, `default.xex` at `0x82000000`, and a 26.9 MiB mapped module. Active game mode, loaded-code build and title update were not established. No rank, prestige or game-mode write was added.

Nebulah now exposes a read-only **Check COD4 module** action when the live title reports `415607E6`. It uses the existing bounded `rte/read` route to read four bytes at the mapped module start and reports whether it sees `MZ`. The live COD4 trial read `4D 5A 90 00` at `0x82000000`; the mapped image does not start with the file's `XEX2` container signature. This proves neither a specific game build nor a safe patch location.

The collapsed **On-disk XEX build** control and the Live game editing tab use the read-only `rte/build` action. It checks the running title and unique XBDM module before and after Neighborhood transfers the process-reported XEX. A direct storage path must use a discovered root. A `\Device\...` path is mapped only through the existing DashLaunch 3.21 drive table after its live export validates that version and the mapped root is discovered; unknown aliases, missing roots and relative segments fail closed. The report contains the process path, resolved file path, actual-byte SHA-256, size, Media ID and XEX versions only if the file Title ID matches. A direct October 8 console call resolved `\Device\Mass0\...` to the discovered `USB0:` root and measured 4,145,152 bytes with SHA-256 `f6b848ac4ecf2b12881223e4c3cd63c49ae36e1fadc6f2179428033274602739`, matching the earlier inspected COD4 file. The running browser bridge still uses its older loaded Python code until it is restarted, so the new UI measurement has host and direct-console proof, not an end-to-end Chrome pass. The report remains `on-disk-xex-only`: it does not identify loaded code or an active title update.

Further AppNET source review establishes workflow candidates, not safe operations:

| Requested edit | Local AppNET evidence | Missing verification |
| --- | --- | --- |
| Rank and prestige | `GForm129.cs` sends `statset` commands through a function pointer loaded from `GClass85.smethod_1`; it also generates some stat values randomly. | Current value, exact active build and title update, bounded value mapping, read-back and rollback. |
| Class names | COD4 quick recovery sends `customclass1` through `customclass5` and `updategamerprofile`. A separate `GForm12.cs` writes five 16-byte class slots at another remotely supplied base address. | A proven COD4 slot address or callable interface, original names, input escaping, read-back and rollback. |
| Unlock all | `GForm129.cs` sends many `statset` commands across challenge/stat fields. | Per-field original values and reversibility; one screenshot cannot prove all unlocks or safe persistence. |
| Game mode | No COD4 mode read/write with verified state was found in the inspected handlers. | Active mode evidence and a reversible, version-bound mode operation. |

The existing Console screen capture can help visually check a changed screen after an edit, but it cannot establish the underlying stat values or persistence. No AppNET command pointer, mutable offset, bulk stat command or unverified write control is enabled in Nebulah.

Before a COD4 mod action is added: measure the exact running XEX and title update, document a stable address or signature with expected original bytes and rollback bytes, verify the same profile on hardware, and apply it only through a short-lived preview bound to that title/build. Reject any mismatch and never auto-apply a recipe on launch. Until then, use the existing manual four-byte preview only with addresses the operator independently knows and accepts.

