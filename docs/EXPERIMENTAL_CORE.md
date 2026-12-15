# Experimental transfer core

Local trial only. Production bridge does not import this module.

RustyBox patterns worth testing in Nebulah Link:

- Plan before write.
- FIFO, one console operation at a time.
- Write under a `.part` name; finalize only after verification.
- Keep partial and failure evidence after an interruption.
- Refuse overwrite by default.
- Stop after uncertain remote completion. Require explicit recovery confirmation.
- Keep adapter boundary separate from HTTP request handling.

`bridge/experimental_core.py` implements these rules as a synchronous state
machine. It has no worker thread. The caller submits plans, then calls
`run_next()` or `drain()`. This preserves Nebulah's single-thread console rule.

RustyBox's FTP/drive-agent process is not copied into Nebulah. Neighborhood uses
Windows COM and PowerShell. The future adapter can translate a plan into one
serialized Neighborhood call while retaining this core's recovery boundary.

## Trial API

```python
from experimental_core import ExperimentalTransferCore, TransferPlan

core = ExperimentalTransferCore(adapter)
job = core.submit(TransferPlan("upload", "local.bin", r"Hdd1:\\local.bin", 1024))
result = core.run_next()
if result.phase.value == "recovery_required":
    # Inspect result.failure, recover console, then require explicit confirmation.
    core.recover(confirmed=True)
```

Adapter failures should raise `CoreAdapterError`. Set `uncertain=True` when the
remote operation may have started or its reply was lost. Unknown exceptions also
latch recovery. Validation failures can set `uncertain=False`.

Run trial tests:

```sh
python -m unittest tests.test_experimental_core -v
```

No FTP, torrent, Usenet, ISO conversion, delete, overwrite, or console operation
is enabled by this trial. Those need separate review and hardware acceptance.

