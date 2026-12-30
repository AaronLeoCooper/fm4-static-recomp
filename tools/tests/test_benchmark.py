# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""Offline benchmark tests. No installation or game assets required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import benchmark as bench


def sample(*times):
    return dict(version=bench.VERSION, build="test", profile="test", source="frame_ms",
                runs=[bench.metrics([ms] * 1000) for ms in times])


class BenchmarkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv = self.root / "test.csv"
        self.log = self.root / "test-runtime.log"
        self.threads = self.root / "test-threads.txt"

    def test_tail_and_rate(self):
        m = bench.metrics([10] * 990 + [20] * 9 + [100])["metrics"]
        self.assertAlmostEqual(m["avg_fps"], 1000000 / 10180)
        self.assertAlmostEqual(m["low_1_fps"], 10000 / 280)
        self.assertEqual(m["low_01_fps"], 10)
        self.assertEqual(m["p99_ms"], 10)
        self.assertNotIn("low_01_fps", bench.metrics([10] * 999)["metrics"])

    def test_invalid_samples(self):
        for values in ([], [1]*99, [0]*100, [-1]*100, [float("nan")]*100, [float("inf")]*100):
            with self.assertRaises(ValueError):
                bench.metrics(values)

    def test_presentmon(self):
        for name in ("FrameTime", "MsBetweenPresents", "msBetweenPresents"):
            self.csv.write_text(f"ProcessID,{name}\n1,NA\n" + "1,8\n"*100, encoding="utf-8-sig")
            source, result = bench.read_csv(self.csv)
            self.assertEqual(source, "FrameTime" if name == "FrameTime" else "MsBetweenPresents")
            self.assertEqual(result["metrics"]["avg_fps"], 125)

    def test_mixed_swap_chains(self):
        self.csv.write_text("SwapChainAddress,FrameTime\n" + "a,10\n"*100 + "b,11\n")
        with self.assertRaisesRegex(ValueError, "swap chain"):
            bench.read_csv(self.csv)

    def test_gpu_csv_is_not_a_frame_capture(self):
        self.csv.write_text("70,300,50\n"*101)
        with self.assertRaisesRegex(ValueError, "expected"):
            bench.read_csv(self.csv)

    def test_trace_window(self):
        self.threads.write_text("window 23:59:59.500 to 00:00:00.500\n")
        lines = []
        for i in range(-51, 52):
            stamp = f"01-01 23:59:59.{1000+i*10:03}" if i < 0 else f"01-02 00:00:00.{i*10:03}"
            event = json.dumps(dict(event="consumed_swap", time_ns=(i+51)*10000000))
            lines.append(f"[2026-{stamp}] [i] [gpu] [t1] CRITICAL_PATH {event}\n")
        self.log.write_text("".join(lines))
        self.assertEqual(bench.read_trace(self.log)[1], bench.metrics([10]*100))
        self.threads.write_text("window 23:59:58.000 to 00:00:00.500\n")
        with self.assertRaisesRegex(ValueError, "rotation"):
            bench.read_trace(self.log)
        self.log.write_text("".join(reversed(lines)))
        with self.assertRaises(ValueError):
            bench.read_trace(self.log)

    def test_untraced_capture(self):
        self.threads.write_text("window 12:00:00.000 to 12:00:01.000")
        self.log.write_text("")
        with self.assertRaisesRegex(ValueError, "trace=true"):
            bench.read_trace(self.log)

    def test_duplicates(self):
        self.csv.write_text("frame_ms\n" + "10\n"*100)
        with self.assertRaisesRegex(ValueError, "repeated"):
            bench.analyze([self.csv]*3, "pc", "a")

    def test_regression(self):
        ref = sample(10, 10, 10)
        for ms, expected in [(9, "pass"), (10, "pass"), (10.4, "warning"),
                             (11, "potential regression")]:
            self.assertEqual(bench.compare(ref, sample(ms, ms, ms))["verdict"], expected)

    def test_noise(self):
        ref = sample(10, 10, 10)
        for candidate in (sample(14), sample(14, 15, 16)):
            self.assertEqual(bench.compare(ref, candidate)["verdict"], "inconclusive")

    def test_incompatible_reports(self):
        for field in ("profile", "source", "version"):
            with self.assertRaises(ValueError):
                bench.compare(sample(10), dict(sample(10), **{field: "FrameTime"}))

    def test_cli(self):
        self.csv.write_text("frame_ms\n" + "10\n"*100)

        def invoke(*args, code=0):
            result = subprocess.run([sys.executable, str(TOOLS / "benchmark.py"), *args],
                                    cwd=self.root, capture_output=True, text=True)
            self.assertEqual(result.returncode, code, result.stderr)
            return result

        args = ["analyze", self.csv, "--profile", "pc", "--build", "dev", "--out", "a"]
        invoke(*args)
        self.assertIn("exists", invoke(*args, code=2).stderr)
        result = invoke("compare", "a.json", "a.json", "--out", "diff")
        self.assertIn("inconclusive", result.stdout)
        self.assertNotIn(str(self.root), (self.root / "a.json").read_text())
        self.assertTrue((self.root / "diff.md").exists())
