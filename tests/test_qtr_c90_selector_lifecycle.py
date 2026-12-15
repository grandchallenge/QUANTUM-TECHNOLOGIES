import multiprocessing as mp
from pathlib import Path
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from qtr_c90_lifecycle import Fence, DrainRequested, LifecycleBlocked


def crash_after_accept(root):
    import os
    Fence(root, "evaluator").begin("class-211/batches-20-21")
    os._exit(71)


class LifecycleFenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.gate = Fence(self.root, "evaluator")

    def test_drain_fences_new_work_but_preserves_accepted_scope(self):
        token = self.gate.begin("class-211/batch-20")
        state = self.gate.drain(1)
        self.assertTrue(state["closed"])
        self.assertEqual(state["active"]["token"], token)
        self.assertEqual(self.gate.drain(1), state)
        with self.assertRaises(LifecycleBlocked):
            self.gate.begin("new")
        self.gate.settle(token)
        with self.assertRaises(DrainRequested):
            Fence(self.root, "evaluator").begin("new")

    def test_race_is_serialized(self):
        for i in range(25):
            gate = self.gate
            barrier = Barrier(2)
            def accept():
                barrier.wait()
                try:
                    return gate.begin("unit")
                except DrainRequested:
                    return None
            def drain():
                barrier.wait()
                return gate.drain(i + 1)
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(accept)
                d = pool.submit(drain)
                token, snapshot = a.result(), d.result()
            self.assertTrue(snapshot["closed"])
            self.assertEqual(snapshot["active"] is not None, token is not None)
            if token:
                gate.settle(token)
            with self.assertRaises(DrainRequested):
                gate.begin("post-fence")
            gate.reopen(i + 1, lambda state: state["active"] is None)

    def test_actual_process_interruption_preserves_unresolved_scope(self):
        p = mp.get_context("fork").Process(target=crash_after_accept, args=(self.root,))
        p.start()
        p.join(5)
        self.assertEqual(p.exitcode, 71)
        restarted = Fence(self.root, "evaluator")
        self.assertEqual(restarted.status()["active"]["scope"], "class-211/batches-20-21")
        with self.assertRaises(LifecycleBlocked):
            restarted.begin("duplicate")
        restarted.drain(1)
        with self.assertRaises(LifecycleBlocked):
            restarted.reopen(1, lambda _: False)
        self.assertTrue(restarted.status()["closed"])
        self.assertIsNotNone(restarted.status()["active"])
        # This callback is a test fixture, not live reconciliation evidence.
        restarted.reopen(1, lambda s: s["active"]["scope"] == "class-211/batches-20-21")
        self.assertFalse(restarted.status()["closed"])

    def test_exceptions_do_not_settle(self):
        with self.assertRaises(OSError):
            with self.gate.accepted("effect-with-unknown-result"):
                raise OSError("transport failed")
        self.assertIsNotNone(self.gate.status()["active"])
        with self.assertRaises(LifecycleBlocked):
            self.gate.check_open()

    def test_stale_generation_and_token_rejected(self):
        token = self.gate.begin("unit")
        with self.assertRaises(LifecycleBlocked):
            self.gate.settle("different-token")
        self.gate.settle(token)
        self.gate.drain(1)
        with self.assertRaises(LifecycleBlocked):
            self.gate.reopen(0, lambda _: True)
        self.gate.reopen(1, lambda _: True)
        with self.assertRaises(LifecycleBlocked):
            self.gate.drain(1)
        self.gate.drain(2)
        with self.assertRaises(LifecycleBlocked):
            self.gate.reopen(1, lambda _: True)

    def test_corruption_and_separate_service_scope(self):
        self.gate.drain(1)
        other = Fence(self.root, "admission")
        self.assertFalse(other.status()["closed"])
        self.gate.path.write_text("{")
        with self.assertRaises(LifecycleBlocked):
            self.gate.begin("unit")


if __name__ == "__main__":
    unittest.main()
