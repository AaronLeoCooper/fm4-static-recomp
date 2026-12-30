# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""Exercise the live reporting pipeline with synthetic logs, never a player save."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import benchmark_live as live


class LiveTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.batch = Path(tmp.name) / "batch"
        self.batch.mkdir()
        self.settings = dict(warmup=5, seconds=12, game="pfp4", preset="current",
                             fps=60, window="1280x720", graphics=[])
        hw = dict(cpu="CPU", adapters=[dict(Name="GPU", DriverVersion="1")])
        self.meta = dict(settings=self.settings, hardware=hw, count=3, build="0.4.0",
                         started="2026-01-01T00:00:00")
        self.window = dict(started="2026-01-01T12:00:06.0000000+08:00",
                           finished="2026-01-01T12:00:18.1000000+08:00", pid=33)
        self.log = ("Vulkan device 'GPU'\nCreated 1280x720 swapchain\npushed: race MSAA\n"
                    "[2026-01-01 12:00:00.100] Input context: driving\n"
                    "[2026-01-01 12:00:01.000] Scripted input: t=3 rt=255\n")
        self.metadata()
        for i in range(1, 4):
            folder = self.batch / f"run-{i}"
            logs = folder / "state/logs"
            logs.mkdir(parents=True)
            (logs / "runtime.log").write_text(self.log)
            (folder / "window.json").write_text(json.dumps(self.window))
            (folder / "capture.csv").write_text(
                "Application,ProcessID,msBetweenPresents,Dropped\n" +
                "fm4_static_recomp.exe,33,10,0\n"*1199 +
                "fm4_static_recomp.exe,33,10,1\n")

    def metadata(self):
        (self.batch / "metadata.json").write_text(json.dumps(self.meta))

    def test_full_pipeline(self):
        with redirect_stdout(StringIO()):
            live.publish(self.batch, save="test")
            live.publish(self.batch, compare="test")
            with self.assertRaises(FileExistsError):
                live.publish(self.batch, save="test")
        self.assertEqual(live.load(self.batch / "comparison.json")["verdict"], "pass")
        data = live.load(self.batch / "report.json")
        self.assertEqual(data["runs"][0]["dropped"], 1)
        self.assertEqual(data["median"]["avg_fps"], 100)
        page = (self.batch / "report.html").read_text(encoding="utf-8")
        self.assertNotIn("__PAYLOAD__", page)
        self.assertNotIn(str(self.batch), page)

    def test_baseline_safety(self):
        for name in ("../escape", "", "other/name"):
            with self.assertRaises(ValueError):
                live.baseline_path(self.batch, name)
        self.meta["count"] = 1
        self.metadata()
        with self.assertRaisesRegex(ValueError, "three"):
            live.publish(self.batch, save="test")

    def test_build_allowed_but_driver_and_config_must_match(self):
        reference = live.assemble(self.batch)[0]
        self.meta["build"] = "0.4.1"
        self.metadata()
        self.assertEqual(live.bench.compare(reference, live.assemble(self.batch)[0])["verdict"], "pass")
        self.settings["fps"] = 120
        self.metadata()
        with self.assertRaises(ValueError):
            live.bench.compare(reference, live.assemble(self.batch)[0])
        self.settings["fps"] = 60
        self.meta["hardware"]["adapters"][0]["DriverVersion"] = "2"
        self.metadata()
        with self.assertRaises(ValueError):
            live.bench.compare(reference, live.assemble(self.batch)[0])

    def test_wrong_pid(self):
        self.window["pid"] = 42
        (self.batch / "run-1/window.json").write_text(json.dumps(self.window))
        with self.assertRaisesRegex(ValueError, "process"):
            live.assemble(self.batch)

    def test_truncated_capture(self):
        path = self.batch / "run-1/capture.csv"
        path.write_text("\n".join(path.read_text().splitlines()[:201]))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            live.assemble(self.batch)

    def test_warmup(self):
        self.settings["warmup"] = 6
        with self.assertRaisesRegex(ValueError, "warm-up"):
            live.check_game(self.log, self.window, self.settings)

    def test_menu_or_release(self):
        for event in ("Input context: menu", "Scripted input: t=9 rt=0"):
            with self.assertRaisesRegex(ValueError, "interrupted"):
                live.check_game(self.log + "[2026-01-01 12:00:09.777] " + event, self.window, self.settings)

    def test_missing_gpu_or_dlss(self):
        with self.assertRaises(ValueError):
            live.check_game(self.log.replace("Vulkan", "Missing"), self.window, self.settings)
        self.settings["preset"] = "dlss"
        with self.assertRaises(ValueError):
            live.check_game(self.log, self.window, self.settings)
