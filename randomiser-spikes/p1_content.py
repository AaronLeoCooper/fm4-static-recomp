# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""Inspect local FM4 files read-only. Report hypothetical unions, never actual rewards."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path, PurePosixPath
import sqlite3
from zipfile import ZipFile

LIMITS = "SELECT Id, MaxGiftCars FROM PlayerLevelDef"

def query(path, sql):
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        return list(db.execute(sql))

def cars(path):
    return dict(query(path, "SELECT Id, lower(MediaName) FROM Data_Car"))

def rewards(path):
    if not query(path, "SELECT 1 FROM sqlite_master WHERE name='Rewards_DriverLevelv3'"):
        return []
    return query(path, "SELECT DriverLevel, SortOrder, Id, RewardCarId FROM Rewards_DriverLevelv3")

def archive_models(archive):
    with ZipFile(archive) as z:
        for entry in z.infolist():
            name = PurePosixPath(entry.filename.replace('\\', '/').lower())
            if name.suffix == ".carbin" and entry.file_size and (
                name.stem == archive.stem.lower() or
                (name.parent.name == name.stem and name.parent.parent.name == "cars")
            ):
                yield name.stem

def check_packages(title):
    # XCONTENT_AGGREGATE_DATA from the checkout SDK, followed by the licence field.
    headers = title / "Headers/00000002"
    packages = [p for p in (title / "00000002").iterdir() if p.is_dir()]
    valid = set()
    for package in packages:
        header = headers / (package.name + ".header")
        if not header.is_file() or header.with_suffix(".installing").exists():
            continue
        with header.open("rb") as source:
            data = source.read(332)
        if (int.from_bytes(data[4:8], "big") == 2
                and data[264:306].split(b"\0")[0].lower() == package.name.encode().lower()
                and int.from_bytes(data[320:324], "big") == int(title.name, 16)
                and data[328:] == b"\xff" * 4):
            valid.add(package)
    print(f"Complete headers: {len(valid)}/{len(packages)}")
    return valid

def report(label, rows, available, limits, groups):
    # SortOrder then row ID is for display only. Show ties before the putative cap.
    ordered = defaultdict(list)
    for group, order, row, car in sorted(rows):
        if car in available:
            ordered[group].append((order, car))
    over = {g: len(v) for g, v in ordered.items() if len(v) > limits[g]}
    total = sum(map(len, ordered.values()))
    capped = sum(min(len(v), limits[g]) for g, v in ordered.items())
    print(f"{label}: {len(available)} models, {len(rows)} reward rows, "
          f"{total} matched rewards, {capped} if capped, over={over}")
    for g in groups:
        print(f"  group {g}, cap {limits[g]}, (sort, car) before cap: {ordered[g]}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, default=Path("../extracted/fm4"))
    parser.add_argument("--title", type=Path, help="checkout Disc 2 title folder")
    parser.add_argument("--pfp", type=Path, help="PFP4 data root")
    parser.add_argument("--groups", type=int, nargs="+", default=[2, 5, 10, 19])
    args = parser.parse_args()
    base = args.stock / "Media/db/gamedb.slt"
    if not base.is_file():
        print("SKIP: supply an extracted --stock folder")
        return
    limits = dict(query(base, LIMITS))
    if set(args.groups) - limits.keys():
        parser.error("Unknown group in --groups")
    catalog = cars(base)
    rows = rewards(base)
    models = {n for z in (args.stock / "Media/cars").glob("*.zip") for n in archive_models(z)}
    disc1 = {i for i, n in catalog.items() if n in models}
    report("Stock Disc 1", rows, disc1, limits, args.groups)
    if args.title and (args.title / "00000002").is_dir():
        complete = check_packages(args.title)
        mapping = query(base, "SELECT ContentId, OfferId FROM ContentOffersMapping WHERE ContentType=1")
        disc2 = set()
        for package in sorted(complete):
            expected = {i for i, offer in mapping if package.name.lower() == f"{offer:016x}"}
            if expected:
                names = {n for z in package.rglob("*.zip") for n in archive_models(z)}
                actual = {i for i, n in catalog.items() if n in names} - disc1
                print(f"Pack {package.name[-4:]}: {len(actual)} additional, "
                      f"mapping delta={sorted(actual ^ expected)}")
                disc2.update(actual)
        report("Stock with packs", rows, disc1 | disc2, limits, args.groups)
    elif args.title:
        print("SKIP: missing Disc 2 content in --title folder")
    if not args.pfp:
        return
    vanilla = args.pfp / "pfp4/modes/vanilla"
    data = vanilla / "gamedb.slt"
    hard = vanilla / "harder-ai/gamedb.slt"
    title = args.pfp / "content/4D530910"
    if not (data.is_file() and hard.is_file() and (title / "00000002").is_dir()):
        print("SKIP: missing Vanilla cache or PFP4 content")
        return
    for path in (data, hard):
        if sorted(rewards(path)) != sorted(rows) or dict(query(path, LIMITS)) != limits:
            raise ValueError("Vanilla rewards or limits differ from stock. Recheck before combining.")
    complete = check_packages(title)
    names = {n for z in (args.pfp / "game/Media/cars").glob("*.zip") for n in archive_models(z)}
    for package in complete:
        for archive in package.rglob("000?_pri_65.zip"):
            names.update(archive_models(archive))
    vanilla_cars = cars(data)
    matched = {i for i, n in vanilla_cars.items() if n in names}
    print("Vanilla missing main models:", sorted(vanilla_cars.keys() - matched))
    additions, offers = [], Counter()
    for patch in sorted((vanilla / "dlc").rglob("*_merge.slt")):
        package = title / "00000002" / patch.relative_to(vanilla / "dlc").parts[0]
        if package not in complete:
            print("Skipped package for", patch.name)
            continue
        assets = {p.stem.lower() for p in package.rglob("*.carbin") if p.parent.parent.name.lower() == "cars"
                  and p.stem.lower() == p.parent.name.lower() and p.stat().st_size}
        extra = cars(patch)
        found = {i for i, n in extra.items() if n in assets}
        matched.update(found)
        patch_rewards = rewards(patch)
        additions.extend(patch_rewards)
        offers.update(i for i, in query(patch, "SELECT ContentId FROM ContentOffersMapping WHERE ContentType=1"))
        print(f"{patch.name}: {len(found)}/{len(extra)} models, {len(patch_rewards)} rewards")
    print("Type 1 mapping multiplicity:", dict(sorted(Counter(offers.values()).items())))
    report("Vanilla with installed models", rows + additions, matched, limits, args.groups)

if __name__ == "__main__":
    main()
