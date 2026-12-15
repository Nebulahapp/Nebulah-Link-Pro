"""RustyBox-inspired core trial. Not wired into production bridge."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bridge"))
from experimental_core import (CoreAdapterError, CorePhase, ExperimentalTransferCore,
                               RecoveryRequired, TransferPlan)


def plan(name="game.bin"):
    return TransferPlan("upload", "local.bin", f"Hdd1:\\{name}", 100)


class ExperimentalCoreTests(unittest.TestCase):
    def test_plan_is_no_overwrite_and_uses_part_name(self):
        self.assertEqual(plan().partial, "Hdd1:\\game.bin.part")
        with self.assertRaises(ValueError):
            TransferPlan("upload", "a", "b", 1, overwrite=True).validate()

    def test_fifo_serialization(self):
        calls = []
        core = ExperimentalTransferCore(lambda p, _cancel: calls.append(p.destination))
        core.submit(plan("one")); core.submit(plan("two"))
        results = core.drain()
        self.assertEqual(calls, ["Hdd1:\\one", "Hdd1:\\two"])
        self.assertEqual([r.phase for r in results], [CorePhase.SUCCEEDED, CorePhase.SUCCEEDED])

    def test_uncertain_failure_latches_recovery_and_preserves_evidence(self):
        def fail(_plan, _cancel):
            raise CoreAdapterError("TRANSFER_CREATE_FAILED", "send", "send completion unknown", offset=64, hresult="0x82DA0101")
        core = ExperimentalTransferCore(fail)
        job = core.submit(plan()); result = core.run_next()
        self.assertEqual(result.job_id, job)
        self.assertEqual(result.phase, CorePhase.RECOVERY_REQUIRED)
        self.assertTrue(core.status()["recovery_required"])
        with self.assertRaises(RecoveryRequired): core.submit(plan("later"))
        self.assertEqual(core.history[0].failure.offset, 64)

    def test_recovery_requires_confirmation_then_allows_new_job(self):
        core = ExperimentalTransferCore(lambda _p, _c: None)
        core.hold = CoreAdapterError("X", "send", "unknown").record
        with self.assertRaises(RecoveryRequired): core.recover(False)
        core.recover(True)
        self.assertFalse(core.status()["recovery_required"])
        self.assertEqual(core.run_next(), None)

    def test_known_failure_does_not_latch(self):
        def fail(_plan, _cancel):
            raise CoreAdapterError("VALIDATION", "plan", "bad input", uncertain=False)
        core = ExperimentalTransferCore(fail); core.submit(plan())
        self.assertEqual(core.run_next().phase, CorePhase.FAILED)
        self.assertFalse(core.status()["recovery_required"])

    def test_cancelled_queued_job_never_calls_adapter(self):
        calls = []
        core = ExperimentalTransferCore(lambda _p, _c: calls.append(True))
        job = core.submit(plan()); self.assertTrue(core.cancel(job))
        self.assertEqual(core.run_next().phase, CorePhase.CANCELLED)
        self.assertEqual(calls, [])

    def test_unknown_adapter_exception_is_not_returned_raw(self):
        core = ExperimentalTransferCore(lambda _p, _c: (_ for _ in ()).throw(RuntimeError("private COM detail")))
        core.submit(plan()); result = core.run_next()
        self.assertNotIn("private COM detail", result.failure.message)
        self.assertTrue(core.status()["recovery_required"])

