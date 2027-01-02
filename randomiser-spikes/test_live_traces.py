# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Check archived diagnostic events, without launching FM4 or reading a save."""
from pathlib import Path
import re
import unittest

RUNS = Path(__file__).resolve().parents[1] / ".local/randomiser/runs"
ONE = "offer level=1 cap=7 rows=7 ids= 340 1261 1374 1037 1082 1061 1047"
TWO = "offer level=2 cap=5 rows=3 ids= 1110 1282 1395"


class Traces(unittest.TestCase):
    def trace(self, name, *events):
        path = RUNS / name / "logs/runtime.log"
        if not path.is_file():
            self.skipTest(f"No private {name} trace")
        text = path.read_text(encoding="utf-8", errors="replace")
        self.assertIn("P5 scene ", text)
        self.assertNotIn("unhandled guest", text.lower())
        actual = re.findall(r"P5 ((?:offer|accepting|reentry) .*)", text)
        self.assertEqual(list(events), actual, name)
        return text

    def test_rev1_sweep_and_cancel(self):
        text = self.trace("revFirst", ONE, "reentry level=1", "accepting level=1 model=340",
                          TWO, "accepting level=2 model=1282")
        self.assertNotIn("P5 answer", text)
        self.assertEqual(text.count("P5 thumbnail end"), 4)
        focus = [int(x) for x in re.findall(
            r"P5 lookup model=(\d+) .*lr=82360938 parent=824FCABC", text)]
        self.assertEqual(focus, [340, 1374, 1082, 1047, 1082, 1374, 340, 1261, 1037, 1061,
                                 1037, 1261, 340, 1110, 1395, 1110, 1282])
        for level, offer in enumerate((ONE, TWO), 1):
            at = text.index(f"P5 query level={level} ")
            direction = re.search(r"Scripted input: .*buttons=000[48]", text[at:])
            self.assertIsNotNone(direction)
            self.assertLess(text.index(offer, at), at + direction.start())

    def test_rev1_other_dialog_and_garage(self):
        text = self.trace("revGarage")
        self.assertRegex(text, r"P5 answer .*action=7E570002")
        self.assertIn("vt=8203AFFC", text)
        self.assertEqual(re.findall(r"P5 lookup model=(\d+)", text), ["1282", "340"])

    def test_post_race(self):
        old = self.trace("race")
        self.assertIn("flow=16 vt=82034114", old)
        text = self.trace("race16", ONE, "accepting level=1 model=340", TWO)
        self.assertEqual(text.count("flow=16 vt=82034114"), 2)
        self.assertIn("flow=17 ", text)

    def test_early_snapshot(self):
        self.trace("raceRetry", ONE, "accepting level=1 model=1261", TWO,
                   "accepting level=2 model=1282")
        text = self.trace("retryGarage")
        self.assertEqual(re.findall(r"P5 lookup model=(\d+)", text), ["1261", "1282"])
        self.trace("raceSaved", TWO)

    def test_vanilla_content_change(self):
        ten = "offer level=10 cap=3 rows=3 ids= 1042 1463 515"
        eleven = "offer level=11 cap=4 rows=4 ids= 326 1334 1037 1285"
        a = self.trace("vanFirst", ten)
        b = self.trace("vanAdded", ten, "accepting level=10 model=1463", eleven)
        self.trace("vanRestored", eleven)
        sweep = ["1042", "515", "1042", "1463"]
        self.assertEqual(re.findall(r"P5 lookup model=(\d+)", a), sweep)
        self.assertEqual(re.findall(r"P5 lookup model=(\d+)", b),
                         sweep + ["326", "1037", "326", "1334", "1285"])

    def test_stock_disc2(self):
        for name in ("pin", "pinAdded"):
            text = self.trace(name, "offer level=2 cap=3 rows=3 ids= 1282 1395 1110")
            self.assertEqual(re.findall(r"P5 lookup model=(\d+)", text),
                             ["1282", "1110", "1282", "1395"])
