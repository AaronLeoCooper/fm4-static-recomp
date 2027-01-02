# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Offline recovery tests plus optional comparisons of private P0/P1 saves."""
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from p4_draws import Run
from p9_recovery import Reload, Trial

PRIVATE = Path(__file__).resolve().parents[1] / ".local/randomiser"


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.pool = set(range(1, 12))
        self.widths = [1, 3, 2]
        run = Run.enter("Café").show(1, self.widths, self.pool, [1], reserve_skipped=True)
        self.offer = run.history[-1].cars
        self.chosen, self.other, _ = self.offer
        self.pending = Trial(run, (1, self.chosen))  # Already owns the selected model.
        self.accepted = self.pending.accept(self.chosen)
        self.garage = self.pending.before + (self.chosen,)
        self.old = Reload(0, self.pending.before, (1, self.offer))
        self.new = Reload(1, self.garage, None)
        parent = PRIVATE / "p9"
        parent.mkdir(parents=True, exist_ok=True)
        work = TemporaryDirectory(dir=parent)
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "trial"

    def test_rollback_allows_different_choice_without_new_draw(self):
        self.accepted.save(self.path)
        retry = Trial.load(self.path).reconcile(self.old, self.pool)
        self.assertEqual(retry, self.pending)
        self.assertEqual(retry.run.show(1, [1, 5], self.pool | {12, 13}, []), self.pending.run)
        awarded = Reload(1, (self.other, *self.pending.before), (2, (12, 13)))
        done = retry.accept(self.other).reconcile(awarded, self.pool | {12, 13})
        self.assertEqual(done.selected, self.other)
        self.assertFalse(done.run.pending)
        self.assertEqual(done.run.used, self.pending.run.used)
        self.assertEqual(done.run.history, self.pending.run.history)

    def test_duplicate_requires_an_extra_instance(self):
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.accepted.reconcile(Reload(1, self.pending.before, None), self.pool)
        done = self.accepted.reconcile(self.new, iter(self.pool))
        done.save(self.path)
        self.assertFalse(done.run.pending)
        self.assertEqual(Trial.load(self.path).reconcile(self.new, self.pool), done)
        with self.assertRaisesRegex(ValueError, "already"):
            done.accept(self.chosen)
        next_run = done.run.show(2, self.widths, self.pool, [])
        self.assertFalse(set(next_run.history[-1].cars) & self.pending.run.used)

    def test_incomplete_or_conflicting_evidence_keeps_pending(self):
        self.accepted.save(self.path)
        for observed in (
            None,                                   # No successful reload.
            Reload(0, self.pending.before, None),   # No picker evidence.
            Reload(0, self.garage, (1, self.offer)),
            Reload(1, self.garage, (1, self.offer)),
            Reload(0, self.pending.before, (1, self.offer[::-1])),
            Reload(1, self.pending.before + (self.other,), None),
            Reload(1, self.garage + (self.other,), None),
            Reload(1, self.garage, (3, (1,))),
            Reload(2, self.garage, None),
        ):
            with self.subTest(observed=observed), self.assertRaises(ValueError):
                Trial.load(self.path).reconcile(observed, self.pool)
        self.assertEqual(Trial.load(self.path), self.accepted)

    def test_content_and_selection_gates(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            self.pending.accept(1)
        with self.assertRaisesRegex(ValueError, "already"):
            self.accepted.accept(self.other)
        with self.assertRaisesRegex(ValueError, "restore"):
            self.accepted.reconcile(self.old, self.pool - {self.other})
        self.assertEqual(self.accepted.reconcile(self.old, self.pool), self.pending)

    def test_interruption_before_every_publish(self):
        done = self.accepted.reconcile(self.new, self.pool)
        for state in (self.pending, self.accepted, done):
            with patch("p9_recovery.os.replace", side_effect=OSError("simulated interruption")):
                with self.assertRaisesRegex(OSError, "interruption"):
                    state.save(self.path)
            if state == self.pending:
                with self.assertRaises(FileNotFoundError):
                    Trial.load(self.path)
            elif state == self.accepted:
                self.assertEqual(Trial.load(self.path), self.pending)
                # Guest saved but selection was lost. Do not infer a particular grant.
                with self.assertRaisesRegex(ValueError, "ambiguous"):
                    Trial.load(self.path).reconcile(self.new, self.pool)
            else:
                self.assertEqual(Trial.load(self.path), self.accepted)
                self.assertEqual(Trial.load(self.path).reconcile(self.new, self.pool), done)
            state.save(self.path)
            self.assertEqual(Trial.load(self.path), state)

    def test_incomplete_or_incompatible_record(self):
        self.accepted.save(self.path)
        good = self.path.read_bytes()
        for bad in (good[:-1], good[:15], b"", good.replace(b"P9-v1", b"P9-v2")):
            self.path.write_bytes(bad)
            with self.assertRaisesRegex(ValueError, "damaged"):
                Trial.load(self.path)


class ArchivedSnapshotTests(unittest.TestCase):
    def pair(self, name):
        folder = PRIVATE / "live" / name / "user/B13EBABEBABEBABE/4D530910/00000001/ForzaProfile"
        if not folder.is_dir():
            self.skipTest(f"missing private {name} save")
        return tuple(sha256((folder / file).read_bytes()).digest()
                     for file in ("ForzaProfile", "PlayerDatabase"))

    def test_identical_pending_save_can_show_different_choices(self):
        pending = self.pair("snapshots/firstPicker")
        self.assertEqual(pending, self.pair("pendingSame"))
        self.assertEqual(pending, self.pair("pendingFiat"))
        self.assertEqual(self.pair("snapshots/secondPicker"), self.pair("pinnedThree"))

    def test_known_claims_and_reload(self):
        first = self.pair("snapshots/firstPicker")
        second = self.pair("snapshots/secondPicker")
        civic = self.pair("snapshots/civic")
        nissan = self.pair("snapshots/f40Drive")
        for i in range(2):
            self.assertEqual(len({first[i], second[i], civic[i], nissan[i]}), 4)
        reboot = self.pair("disc2Civic")
        self.assertNotEqual(civic[0], reboot[0])
        self.assertEqual(civic[1], reboot[1])


if __name__ == "__main__":
    unittest.main()
