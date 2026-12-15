# Transfer recovery patch — local handoff

Updated: 2026-10-05
Workstream: Nebulah Link / Web App; recovery after interrupted SendFile.
Public baseline: d1a5abdace4c38620223062aa3b979c9f75e9906 (Trial 6).
Local snapshot before patch: fc4594e7a47465c5716afddd30e04a49a8ebca33.
Status: Trial 7 public-testing publication; not a stable release.

2026-10-06 maintainer update: the reported freeze was traced to a separate
console-side issue unrelated to Nebulah transfer testing. The historical
reproduction notes below record what was observed before that cause was known;
they do not establish a Nebulah upload defect. Normal transfer acceptance and
failure recovery still require their own hardware evidence. The freeze's root
cause is no longer an open Nebulah release blocker; the remaining hardware
acceptance work is separate.

## Hardware evidence supplied by the user

HDD downloads matched fixture hashes through 16 MiB, including empty files and
64 KiB boundaries. USB downloads matched six fixture hashes through 16 MiB.
Overwrite refusal preserved the original file hash. Cancellation was reported
with both retained-partial and no-leftover observations on different attempts.
Network loss during preflight returned an error and browsing recovered without
restarting the bridge. Network loss during SendFile caused a message-free Xbox
freeze requiring restart. Terminal: TRANSFER_CREATE_FAILED, transfer-create,
x86, HRESULT 0x82DA0101. Browser responses were also interrupted; causality is
not established. Stable release remains blocked. Do not repeat unplug testing.

## Implemented

- Bridge-wide, in-memory recovery hold blocks further console calls after
  transfer adapter errors or process timeout. The original diagnostic survives.
- Explicit confirmed reconnect probes status once. Only success clears the
  hold; failure preserves evidence. No transfer is replayed.
- Existing single-thread HTTP serialization remains. Browser pairing has no idle
  activity request or countdown; requests still have bounded transport deadlines.
- Bulk COM timeout remains 180 seconds. Parent process deadline is 210 seconds;
  browser transfer deadline is 300 seconds. Other adapter operations
  remain 40 seconds. A forced process timeout still means uncertain console state.
- Failure phase records sending/verifying/finalizing; failed state is not changed
  to cancelled by cleanup. Partial existence is not claimed merely from a name.
- Hash verification, no-overwrite checks, local data and remote partials preserved.

## Checks actually run

143 Python tests and 39 JavaScript tests passed. Added host cases cover held
routes, queued HTTP status after failure, explicit reconnect success/failure,
timeout/malformed replies, preserved diagnostic/phase, and coalesced activity.
JavaScript syntax and git diff checks passed. Synthetic fixtures only; no Xbox
or Windows COM was contacted by these tests.

## Limits and next action

This does not identify or fix a confirmed XBDM/kernel crash. A bridge cannot
recover a frozen console, undo bytes already sent, or cancel synchronous COM
safely mid-call. Requests still wait during COM. The hold is not persisted over a
bridge process restart, which does not itself establish console recovery.

Next: review this patch and perform normal connected Windows/browser checks,
including refresh and persistent pairing. Use host fault injection for failure checks;
physical disconnect acceptance remains paused. Do not promote to stable until
the console-freeze cause and hardware acceptance are resolved.


## Interruption reproduction follow-up

User reports normal connected operation with the patch installed; no freeze was
reproduced without unplugging Ethernet. This is normal-use evidence, not failure
acceptance. Physical interruption tests remain paused.

Host matrix: send failure before creation; 1,024-byte partial write; lost send
reply after full write; read-back loss; rename failure before mutation; lost
rename reply after mutation; stalled real Python child with accelerated deadline;
closed browser during failed-transfer response. All eight new tests pass, in
addition to eight recovery tests. No PowerShell/COM or Xbox access occurs.
Lost rename acknowledgement intentionally leaves a possible final file; no retry,
rename, overwrite, or assertion of final-file absence is made after that failure.

Run the 16 safe cases from the project root:

```powershell
py -3 -m unittest discover -s tests -p "test_transfer*.py" -v
```

Run the complete host suite:

```powershell
py -3 -m unittest discover -s tests -v
```

There is no compilation step for these Python/JavaScript changes. Windows COM
and genuine console crash reproduction remain unverified. This work is included in Trial 7 public testing.


## Windows cleanup correction

The Windows Python 3.14 run reported 16 errors, all during temporary workspace.db
cleanup (WinError 32), plus unclosed-connection ResourceWarnings. SQLite transaction
contexts did not close their connections. The stores and JSON exporter now use a
shared context manager that commits/rolls back and always closes in finally.
Migration-test fixtures use it too. No garbage-collection workaround or ignored
cleanup error was added. Three regression tests retain connection references and
assert closure, committed data, rollback, and cleanup on export exceptions.

146 Python tests pass on the available Linux host; the 16 interruption/recovery
cases pass. Windows rerun remains required. This fixes a PC-side resource leak,
not the unresolved console freeze. This work is included in Trial 7 public testing.


## Windows acceptance and publication — 2026-10-05

The maintainer reran all 16 interruption/recovery tests: OK (1.279 seconds).
The full 146-test Python suite then passed on Windows: OK (9.390 seconds).
The SQLite cleanup failure is resolved in that run. These are host tests; they
must not be represented as a fix or acceptance of the Xbox Ethernet-loss freeze.
Public publication was explicitly requested after these results. Trial 7 remains
public testing, with the stable-release blocker and no-unplug guidance retained.

