# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""Synthetic checks for the P4 model. Run from the repository root via unittest discovery."""

import unittest
from itertools import combinations
from unittest.mock import patch

from p4_draws import Run, draw, rank

class DrawTests(unittest.TestCase):
    def test_utf8_vector_and_catalogue_order(self):
        widths = [2, 3, 3, 2]
        run = Run.enter("  Café  ").show(3, widths, range(1, 8), [1, 2, 3], reserve_skipped=True)
        self.assertEqual(run.seed, b"Caf\xc3\xa9")
        self.assertEqual([o.cars for o in run.history], [(1, 2), (3, 4, 6), (5, 7, 6), (4, 2)])
        shuffled = [7, 6, 5, 4, 3, 2, 1, 2]
        self.assertEqual(run, Run.enter("Café").show(3, widths, shuffled, [3, 2, 1], reserve_skipped=True))
        self.assertNotEqual(rank(run.seed, 0, 1), rank(Run.enter("café").seed, 0, 1))
        with self.assertRaisesRegex(ValueError, "empty seed"):
            Run.enter(" \t")

    def test_tie_break_by_id(self):
        with patch("p4_draws.sha256") as fake:
            fake.return_value.digest.return_value = bytes(32)
            self.assertLess(rank(b"S", 0, 1), rank(b"S", 0, 2))

    def test_eligibility_and_impossible_width(self):
        run = Run.enter("A")
        first = run.show(0, [2], [1, 2, 3], [1, 3, 4])
        self.assertEqual(set(first.history[0].cars), {1, 3})
        for width in (0, 3):
            with self.assertRaisesRegex(ValueError, "unique"):
                run.show(0, [width], [1, 2, 3], [1, 3, 4])
        self.assertFalse(run.history)

    def test_refills_preserve_each_cycle_and_screen_uniqueness(self):
        for size in range(1, 14):
            pool = frozenset(range(size))
            for width in range(1, size + 1):
                used = frozenset()
                cycle = set()
                for reward in range(40):
                    cars, used = draw(b"cycles", reward, width, pool, used)
                    self.assertEqual(len(cars), width)
                    self.assertEqual(len(set(cars)), width)
                    for car in cars:
                        if cycle == pool:
                            cycle.clear()
                        self.assertIn(car, pool - cycle)
                        cycle.add(car)
                    self.assertEqual(used, cycle)

    def test_seven_starters_reserve_only_the_displayed_subset(self):
        widths = [7, 7]
        pool = set(range(14))
        starters = set(range(8))
        run = Run.enter("Picker")
        screen = run.show(0, widths, pool, starters)
        offered = set(screen.history[0].cars)
        self.assertEqual(len(offered), 7)
        self.assertTrue(offered < starters)
        self.assertEqual(screen.used, offered)
        prize = screen.claim(min(offered), pool).show(1, widths, pool, starters)
        self.assertEqual(set(prize.history[1].cars), pool - offered)
        skipped = run.show(1, widths, pool, starters, reserve_skipped=True)
        self.assertFalse(skipped.history[0].displayed)
        self.assertEqual(prize.history[1], skipped.history[1])
        # Multiple package mappings cannot substitute for missing models.
        with self.assertRaisesRegex(ValueError, "unique"):
            run.show(0, widths, pool - {6, 7}, [*starters, 0, 1])

    def test_cap_only_consumes_the_choices_that_reach_the_screen(self):
        for candidates in (6, 8):
            pool = set(range(7 + candidates))
            widths = [7, 5, candidates - 5]
            first = Run.enter("Cap").show(1, widths, pool, range(8), reserve_skipped=True)
            self.assertEqual(len(first.used), 12)
            next_run = first.claim(first.history[1].cars[0], pool).show(2, widths, pool, [])
            self.assertEqual(set(next_run.history[2].cars), pool - first.used)

    def test_interrupted_sequence_keeps_queued_prizes_and_changes_only_unseen_widths(self):
        base = set(range(17))
        expanded = set(range(22))
        widths = [7, 7, 3, 2]
        updated = [7, 7, 5, 5]
        intro = Run.enter("Queue").show(0, widths, base, range(8))
        start = intro.claim(intro.history[0].cars[0], base)
        with self.assertRaisesRegex(ValueError, "still due"):
            start.show(3, widths, base, [])
        first = start.show(1, widths, base, [])
        before_second = Run.restore(first.claim(first.history[1].cars[0], base).snapshot())
        with self.assertRaisesRegex(ValueError, "still due"):
            before_second.show(3, widths, base, [])
        second = before_second.show(2, widths, base, [])
        paused = Run.restore(second.snapshot())
        with self.assertRaisesRegex(ValueError, "pending"):
            paused.show(3, updated, expanded, [], reserve_skipped=True)
        self.assertEqual(paused.show(2, updated, expanded, []), second)
        claimed = paused.claim(paused.history[2].cars[0], expanded)
        third = Run.restore(claimed.snapshot()).show(3, updated, expanded, [])
        self.assertEqual([len(o.cars) for o in third.history], [7, 7, 3, 5])
        self.assertTrue(all(o.displayed for o in third.history))
        self.assertEqual(set(third.history[3].cars), expanded - base)
        self.assertEqual(third.used, expanded)

    def test_mid_career_replay_and_choice_independence(self):
        widths = [3] + [5] * 21
        pool = range(1, 75)
        starters = range(1, 9)
        late = Run.enter("B").show(21, widths, pool, starters, reserve_skipped=True)
        self.assertEqual([o.displayed for o in late.history], [False] * 21 + [True])
        for choice in (0, -1):
            run = Run.enter("B")
            for level in range(21):
                run = run.show(level, widths, pool, starters)
                run = run.claim(run.history[-1].cars[choice], pool)
            run = run.show(21, widths, pool, starters)
            self.assertEqual(run.history[-1], late.history[-1])
            self.assertEqual(run.used, late.used)

    def test_all_two_screen_transitions_with_four_models(self):
        pools = [set(c) for size in range(1, 5) for c in combinations(range(4), size)]
        steps = [(p, width) for p in pools for width in range(1, len(p) + 1)]
        for before, first_width in steps:
            first = Run.enter("P4").show(0, [first_width], before, before)
            run = Run.restore(first.claim(first.history[0].cars[0], before).snapshot())
            for after, width in steps:
                widths = [first_width, width]
                new = run.show(1, widths, after, [])
                self.assertEqual(new, run.show(1, widths, sorted(after, reverse=True), []))
                self.assertEqual(len(set(new.history[-1].cars)), width)
                seen = set(run.used)
                for car in new.history[-1].cars:
                    if after <= seen:
                        seen.clear()
                    self.assertIn(car, after - seen)
                    seen.add(car)
                self.assertEqual(seen, new.used)

    def test_pending_reload_and_changed_dlc(self):
        first = Run.enter("C").show(0, [2], [1, 2, 3], [1, 2])
        saved = Run.restore(first.snapshot())
        expanded = [1, 2, 3, 4]
        self.assertEqual(first, saved.show(0, [1, 2], expanded, [1]))
        for operation in (lambda: saved.show(0, [2], [1, 3], [1]), lambda: saved.claim(1, [1, 3])):
            with self.assertRaisesRegex(ValueError, "restore content"):
                operation()
        next_run = saved.claim(1, expanded).show(1, [1, 2], expanded, [1])
        self.assertEqual(set(next_run.history[-1].cars), {3, 4})
        self.assertEqual(next_run.history[0], first.history[0])

    def test_pending_dlc_restored_before_claim_after_width_shrinks(self):
        base = [1, 2, 3]
        dlc = [4, 5, 6]
        full = base + dlc
        initial = Run.enter("A").show(1, [1, 5], full, [1], reserve_skipped=True)
        saved = Run.restore(initial.snapshot())
        self.assertTrue(set(dlc).issubset(saved.history[-1].cars))
        with self.assertRaisesRegex(ValueError, r"restore content for car IDs \[4, 5, 6\]"):
            saved.show(1, [1, 2], base, [1])
        with self.assertRaisesRegex(ValueError, "restore content"):
            saved.claim(2, base)
        self.assertEqual(saved.show(1, [1, 2], full, [1]), initial)
        # Missing cars no longer block progress after claim. Only new widths apply.
        next_run = Run.restore(saved.claim(2, full).snapshot()).show(2, [1, 2, 3], base, [1])
        self.assertEqual(next_run.history[:2], initial.history)
        self.assertEqual(set(next_run.history[-1].cars), set(base))

    def test_variable_widths_and_skipped_draws_survive_restarts(self):
        widths = [2, 3, 1, 4, 2, 5, 3]
        pool = range(1, 8)
        starters = [1, 2, 3]
        run = Run.enter(" Café ")
        for reward in (1, 4, 6):
            offer = run.show(reward, widths, reversed(pool), starters, reserve_skipped=True)
            restored = Run.restore(offer.snapshot())
            self.assertEqual(restored, offer)
            run = Run.restore(restored.claim(restored.history[-1].cars[0], pool).snapshot())
        fresh = Run.enter("Café").show(6, widths, pool, starters, reserve_skipped=True)
        self.assertEqual([o.cars for o in run.history], [o.cars for o in fresh.history])
        self.assertEqual([i for i, o in enumerate(run.history) if o.displayed], [1, 4, 6])
        self.assertEqual(run.used, fresh.used)

    def test_visible_history_alone_cannot_recover_skipped_starter(self):
        # Install car 3 before or after the first screen. Both show only car 2.
        full = [1, 2, 3]
        widths = [1, 1, 1]
        starters = [1, 3]
        early = Run.enter("Seed10").show(1, widths, full, starters, reserve_skipped=True)
        late = Run.enter("Seed10").show(1, widths, [1, 2], starters, reserve_skipped=True)
        self.assertEqual(early.history[1], late.history[1])
        self.assertEqual(early.history[1].cars, (2,))
        for run, reserved, expected in ((early, 3, 1), (late, 1, 3)):
            self.assertEqual(run.history[0].cars, (reserved,))
            saved = Run.restore(run.claim(2, full).snapshot())
            self.assertEqual(saved.show(2, widths, full, starters).history[2].cars, (expected,))

    def test_corrupt_or_incompatible_snapshot_blocks_resume(self):
        data = Run.enter("F").show(0, [1], [1], [1]).snapshot()
        with self.assertRaisesRegex(ValueError, "version"):
            Run.restore(data.replace(b"P4-v1", b"P4-v2"))
        with self.assertRaisesRegex(ValueError, "damaged"):
            Run.restore(data[:-1])

    def test_removed_and_restored_car_stays_used_before_refill(self):
        first = Run.enter("D").show(0, [1], [1, 2, 3], [1])
        second = first.claim(1, [1, 2, 3]).show(1, [1, 1], [2, 3], [])
        third = second.claim(second.history[-1].cars[0], [2, 3]).show(2, [1] * 3, [1, 2, 3], [])
        self.assertEqual(third.used, {1, 2, 3})
        self.assertNotIn(1, third.history[-1].cars)

    def test_pending_cannot_be_skipped_or_claimed_twice(self):
        run = Run.enter("E").show(0, [1], [1, 2], [1])
        with self.assertRaisesRegex(ValueError, "pending"):
            run.show(1, [1, 1], [1, 2], [1])
        with self.assertRaisesRegex(ValueError, "not offered"):
            run.claim(2, [1, 2])
        claimed = run.claim(1, [1, 2])
        with self.assertRaisesRegex(ValueError, "pending"):
            claimed.claim(1, [1, 2])
        with self.assertRaisesRegex(ValueError, "past"):
            claimed.show(0, [1], [1, 2], [1])

if __name__ == "__main__":
    unittest.main()
