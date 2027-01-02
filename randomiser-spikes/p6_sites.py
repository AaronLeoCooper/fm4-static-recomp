# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Recheck the P5 diagnostic sites on two local stock Disc 1 extractions."""
import argparse
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import code_images as ci  # noqa: E402
from port_release import Port, calls  # noqa: E402

# References in functions with matching normalized bodies. Colour screen,
# exit dialog and grant child are checked separately via their method slots.
TABLES = {
    0x82034114: 0x820346B4,  # picker
    0x8204D1EC: 0x8204D82C,  # list
    0x82054D74: 0x820553B4,  # provider
    0x82055A54: 0x820560A4,  # source
    0x820D273C: 0x820D2EDC,  # result
    0x820304DC: 0x82030A4C,  # colour model
    0x8202804C: 0x8202886C,  # confirmation
    0x82045E7C: 0x820464BC,  # grant
    0x8203AA4C: 0x8203AFFC,  # garage
    0x8204649C: 0x82046AD4,  # splash
}
SLOTS = [
    (0x82034114, 0x820346B4, 0x08, 0x825DD6F8, 0x824E92E8),
    (0x82034114, 0x820346B4, 0x14, 0x8250EAC8, 0x82513CB0),
    (0x82034114, 0x820346B4, 0x74, 0x825361E0, 0x8253B4C8),
    (0x82034114, 0x820346B4, 0x90, 0x8297A0E8, 0x829856B0),
    (0x82034114, 0x820346B4, 0xF8, 0x82508190, 0x8250D230),
    (0x82055A54, 0x820560A4, 0x08, 0x8266F830, 0x82675098),
    (0x820D273C, 0x820D2EDC, 0x48, 0x8284E070, 0x82854AD8),
    (0x820D273C, 0x820D2EDC, 0xA0, 0x8284CA80, 0x828534C0),
    (0x82027614, 0x82027E34, 0x08, 0x824FBC80, 0x824FFFD8),
    (0x82027614, 0x82027E34, 0x14, 0x82506A40, 0x8250BA70),
    (0x82045E7C, 0x820464BC, 0x14, 0x825F2AD0, 0x825F90D0),
    (0x82024B6C, 0x820250BC, 0x14, 0x825A6698, 0x825ACC08),
    (0x8202A88C, 0x8202B214, 0x08, 0x825D93D0, 0x825DFCC8),
    (0x8202A88C, 0x8202B214, 0x14, 0x825C5500, 0x825CBEB8),
]
# Direct transfers need independent checks because normalization masks targets.
TRANSFERS = [
    (0x825DD6F8, 0x824E92E8, 0x825141E8, 0x82519578),
    (0x825086F0, 0x8250D790, 0x82665FC0, 0x8266B908),
    (0x8266F860, 0x826750C8, 0x824F9970, 0x824FDD30),
    (0x824F9994, 0x824FDD54, 0x824F5C18, 0x824F9CC0),
    (0x8266F894, 0x826750FC, 0x82837C08, 0x8283E1A0),
    (0x8284E0D0, 0x82854B38, 0x8284D258, 0x82853C30),
    (0x824F88A8, 0x824FCAB8, 0x82360DD0, 0x82360908),
    (0x825F2AEC, 0x825F90EC, 0x825EEF88, 0x825F55F8),
    (0x825EEFD8, 0x825F5648, 0x8242FB38, 0x82432FC0),
]
# These four leaf routines lack PDATA. Compare all instructions through return.
LEAVES = {0x825DD6F8: 1, 0x8284CA80: 5, 0x824F5C18: 27, 0x825F2AD0: 8}


def models(root):
    database = root.resolve() / "Media/db/gamedb.slt"
    db = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        return db.execute("""
            SELECT Id, DisplayName, ModelShort FROM Data_Car
            WHERE Id = 340 OR Id IN (
                SELECT RewardCarId FROM Rewards_DriverLevelv3 WHERE DriverLevel IN (1, 2)
            ) ORDER BY Id
        """).fetchall()
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("revision", type=Path)
    args = parser.parse_args()
    first, second = ci.identify(args.stock), ci.identify(args.revision)
    print(first.name, "->", second.name)
    if (first.image, second.image) != ("1.0", "rev1"):
        raise SystemExit("Expected 1.0 then Rev 1 code images.")
    names = models(args.stock)
    if len(names) != 13 or names != models(args.revision):
        raise SystemExit("P5 model catalogue or name keys differ.")
    old, new = ci.load_xex(args.stock), ci.load_xex(args.revision)
    votes = Port(old, new).data(TABLES)
    for address, expected in TABLES.items():
        if set(votes[address]) != {expected}:
            raise SystemExit(f"Missing or inconsistent references for 0x{address:08X}")
    bodies = {(0x82674CA8, 0x8267A4C8), (0x825DDC80, 0x825E43A8),
              (0x8297F150, 0x8298A320), (0x82981998, 0x8298C810)}
    for vt, rev, slot, a, b in SLOTS:
        for image, table, target in ((old, vt, a), (new, rev, b)):
            if ci.words(image, table + slot, 4) != [target]:
                raise SystemExit(f"Unexpected slot 0x{table:08X}+0x{slot:X}")
        bodies.add((a, b))
    for a, b, target, other in TRANSFERS:
        if calls(old, a, 4) != [target] or calls(new, b, 4) != [other]:
            raise SystemExit(f"Unexpected branch at 0x{a:08X} or 0x{b:08X}")
        bodies.add((target, other))
    for a, b in sorted(bodies):
        if a in LEAVES:
            size = LEAVES[a] * 4
        else:
            owner = ci.owner(old, a)
            if not owner or owner[0] != a or ci.owner(new, b) != (b, owner[1]):
                raise SystemExit(f"Unexpected function bounds for 0x{a:08X} or 0x{b:08X}")
            size = owner[1]
        if ci.normalise(old, a, size) != ci.normalise(new, b, size):
            raise SystemExit(f"Function differs at 0x{a:08X} -> 0x{b:08X}")
    print(f"Matched {len(names)} model/name triples, {len(TABLES)} vtables by reference, "
          f"{len(SLOTS)} slots, {len(TRANSFERS)} transfers and {len(bodies)} normalized bodies.")


if __name__ == "__main__":
    main()
