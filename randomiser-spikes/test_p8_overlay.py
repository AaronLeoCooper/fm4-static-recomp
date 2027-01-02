# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Synthetic database and asset fixtures only."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import p8_overlay as overlay


class OverlayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        private = patch.object(overlay, "PRIVATE", self.root / "sessions")
        private.start()
        self.addCleanup(private.stop)
        self.game = self.root / "game"
        self.base = self.game / overlay.DATABASE
        self.base.parent.mkdir(parents=True)
        (self.game / "default.xex").write_bytes(b"synthetic")
        with closing(sqlite3.connect(self.base)) as db:
            db.executescript("""
                CREATE TABLE PlayerLevelDef (Id INTEGER PRIMARY KEY, XP INT, MaxGiftCars INT);
                INSERT INTO PlayerLevelDef VALUES (1,10,5),(2,20,2),(3,30,1);
                CREATE TABLE Rewards_DriverLevelv3
                    (Id INTEGER PRIMARY KEY, DriverLevel INT, RewardCarId INT, SortOrder INT);
                INSERT INTO Rewards_DriverLevelv3 VALUES
                    (1,1,10,100),(2,1,11,200),(3,1,12,300),(4,2,11,100),(5,2,12,200),(6,3,13,100);
                CREATE TABLE Data_Car (Id INTEGER PRIMARY KEY, MediaName TEXT, IsDrivable INT, IsUnicorn INT);
                INSERT INTO Data_Car VALUES
                    (10,'Ten',1,0),(11,'Eleven',1,0),(12,'Twelve',1,0),(13,'Thirteen',0,0),
                    (14,'Fourteen',1,1),(1215,'Null',1,0);
            """)
        self.original = self.base.read_bytes()
        self.pool = {10, 11, 12, 13, 14}
        self.patches = [(1, 2, 7, 13), (1, 1, 8, 14), (3, 100, 500, 13)]

    def tearDown(self):
        self.assertEqual(self.base.read_bytes(), self.original)

    def test_width_order_keys_and_reservations(self):
        seen = overlay.schedule(self.base, {10, 11, 12}, [], 1, 1, "seed")[1].cars
        self.assertEqual(len(seen), 3)
        patches = [(1, 5, 7, 13), (1, 6, 8, 14), (3, 100, 500, 13)]
        plan = overlay.schedule(self.base, self.pool, patches, 1, 2, "seed", seen)
        self.assertEqual(plan[1].width, 5)
        self.assertEqual(set(plan[2].cars), {13, 14})
        target = overlay.stage(self.base, "reopen", plan)
        caps = dict(overlay.content.query(target, overlay.content.LIMITS))
        self.assertEqual(caps, {1: 3, 2: 2, 3: 1})
        rows = overlay.content.rewards(target)
        self.assertEqual(len(set(r[2] for r in rows + patches)), len(rows + patches))
        self.assertIn((3, 100, 6, 13), rows)
        self.assertEqual(tuple(car for g, _, _, car in sorted(rows + patches) if g == 1)[:3], seen)
        self.assertEqual(overlay.content.query(target, "SELECT XP FROM PlayerLevelDef ORDER BY Id"),
                         [(10,), (20,), (30,)])

    def test_missing_then_restored(self):
        with self.assertRaisesRegex(ValueError, r"restore content for car IDs \[13\]"):
            overlay.schedule(self.base, self.pool - {13}, [], 1, 1, "seed", [13, 10, 11])
        self.assertFalse(overlay.PRIVATE.exists())
        plan = overlay.schedule(self.base, self.pool, [], 1, 1, "seed", [13, 10, 11])
        self.assertEqual(plan[1].cars, (13, 10, 11))

    def test_reallocate_ids_after_install(self):
        first = overlay.schedule(self.base, self.pool, [], 1, 1, "seed")[1]
        patch = [(3, 100, first.first_id, 13)]
        again = overlay.schedule(self.base, self.pool, patch, 1, 1, "seed", first.cars)[1]
        self.assertEqual(first.cars, again.cars)
        self.assertGreater(again.first_id, first.first_id)

    def test_reserve_every_seen_model(self):
        pool = self.pool | {15, 16}
        plan = overlay.schedule(self.base, pool, [], 1, 2, "seed", [10, 11, 12], [13, 14])
        self.assertEqual(set(plan[2].cars), {15, 16})

    def test_reject_ambiguous_or_exhausted_keys(self):
        for rows in [[(1, 100, 6, 12)], self.patches, [(3, 100, 0x7fffffff, 12)]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                overlay.schedule(self.base, self.pool, rows, 1, 1, "seed")

    def test_bad_pin_and_empty_draw(self):
        for pin in [[], [10, 10], list(range(10, 16))]:
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                overlay.schedule(self.base, self.pool, [], 1, 1, "seed", pin)
        with self.assertRaises(ValueError):
            overlay.schedule(self.base, {13}, [], 1, 1, "seed")

    def test_interrupted_before_publication(self):
        plan = overlay.schedule(self.base, self.pool, [], 1, 1, "seed")
        with patch.object(Path, "rename", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            overlay.stage(self.base, "interrupted", plan, complete=True)
        self.assertFalse((overlay.PRIVATE / "interrupted" / overlay.DATABASE).exists())
        with self.assertRaises(FileExistsError):
            overlay.stage(self.base, "interrupted", plan)
        clean = overlay.stage(self.base, "clean", plan, complete=True)
        self.assertFalse(clean.samefile(self.base))
        exe = overlay.PRIVATE / "clean/default.xex"
        self.assertEqual(exe.read_bytes(), b"synthetic")
        self.assertFalse(exe.samefile(self.game / "default.xex"))

    def test_reject_path_escape_and_active_journal(self):
        plan = overlay.schedule(self.base, self.pool, [], 1, 1, "seed")
        with self.assertRaises(ValueError):
            overlay.stage(self.base, "../elsewhere", plan)
        self.base.with_suffix(".slt-journal").touch()
        with self.assertRaises(ValueError):
            overlay.stage(self.base, "busy", plan)

    def test_assets_and_package_header(self):
        cars = self.game / "Media/cars"
        cars.mkdir()
        for name in ["ten", "thirteen", "fourteen", "null"]:
            with ZipFile(cars / f"{name}.zip", "w") as archive:
                archive.writestr(f"{name}.carbin", b"fixture")
        self.assertEqual(overlay.scan(self.game, None), ({10}, []))
        title = self.root / "4D530910"
        package = title / "00000002/abc"
        package.mkdir(parents=True)
        with ZipFile(package / "0001_pri_65.zip", "w") as archive:
            archive.writestr("Cars/eleven/eleven.carbin", b"fixture")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            overlay.scan(self.game, title)
        header = title / "Headers/00000002/abc.header"
        header.parent.mkdir(parents=True)
        data = bytearray(332)
        data[7] = 2
        data[264:267] = b"abc"
        data[320:324] = bytes.fromhex(title.name)
        data[328:] = bytes.fromhex("ffffffff")
        header.write_bytes(data)
        self.assertEqual(overlay.scan(self.game, title), ({10, 11}, []))
