# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Inspect English Vanilla reward lookups locally. Never writes to supplied data or logs."""
import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import struct
import subprocess
import tempfile
from zipfile import ZipFile
import zlib

PRIVATE = Path(__file__).resolve().parents[1] / ".local/randomiser/catalogue"
INDEX = PRIVATE / "english.json"

def car_table(path):
    """Method 21 stores XMem blocks. Rewrap for the Windows LZX decoder."""
    with ZipFile(path) as archive:
        entry = next((item for item in archive.infolist()
                      if item.filename.replace("\\", "/").lower() in ("en/data_car.str", "data_car.str")), None)
        if not entry:
            return None
        if entry.compress_type != 21:
            return archive.read(entry)
        stream = archive.fp
        stream.seek(entry.header_offset + 26)
        stream.seek(sum(struct.unpack("<HH", stream.read(4))), 1)
        data = stream.read(entry.compress_size)
    # Same two header shapes as ParseXmemPayload in src/ui/hostui/ui_archive.cpp.
    blocks = []
    total = offset = 0
    while total < entry.file_size:
        if data[offset] == 255:
            size, packed = struct.unpack_from(">HH", data, offset + 1)
            offset += 5
        else:
            packed = struct.unpack_from(">H", data, offset)[0]
            size = min(32768, entry.file_size - total)
            offset += 2
        if not packed or not size or offset + packed > len(data) or total + size > entry.file_size:
            raise ValueError("Invalid XMem block")
        blocks.append(struct.pack("<IHH", 0, packed, size) + data[offset:offset + packed])
        total += size
        offset += packed
    member = struct.pack("<IIHHHH", total, 0, 0, 0x5021, 0, 0x20) + b"file.bin\0"
    size = 44 + len(member) + sum(map(len, blocks))
    header = struct.pack("<4sIIIIIBBHHHHH", b"MSCF", 0, size, 0, 44, 0, 3, 1, 1, 1, 0, 42, 0)
    for window in (17, 16, 15):
        folder = struct.pack("<IHH", 44 + len(member), len(blocks), (window << 8) + 3)
        with tempfile.TemporaryDirectory(dir=PRIVATE) as tmp:
            cab = Path(tmp) / "table.cab"
            out = Path(tmp) / "file.bin"
            cab.write_bytes(header + folder + member + b"".join(blocks))
            subprocess.run(["expand.exe", str(cab), str(out)], capture_output=True)
            if out.exists():
                result = out.read_bytes()
                if len(result) == total and zlib.crc32(result) == entry.CRC:
                    return result
    raise ValueError(f"Could not verify string table in {path.name}")

def strings(path):
    data = car_table(path)
    if data is None:
        return
    if not data.startswith(b"LSB2"):
        raise ValueError("Unsupported string table")
    start = struct.unpack_from(">I", data, 20)[0]
    count = struct.unpack_from(">I", data, start + 4)[0]
    base = start + 8 + 6 * (count + 1)
    for i in range(count):
        key, offset = struct.unpack_from(">HI", data, start + 8 + i * 6)
        pos = base + 2 * offset
        text = data[pos:pos + 512].decode("utf-16be", "ignore").split("\0")[0]
        if text.strip():
            yield key, text

def build(data):
    cache = data / "pfp4/modes/vanilla"
    tables = [data / "game/Media/StringTables/EN.zip", *(data / "content").rglob("StringTables_pri_*.zip")]
    PRIVATE.mkdir(parents=True, exist_ok=True)
    names = defaultdict(set)
    for table in tables:
        for key, text in strings(table):
            names[key].add(text)
    groups = defaultdict(list)
    for file in [cache / "gamedb.slt", *(cache / "dlc").rglob("*_merge.slt")]:
        with closing(sqlite3.connect(file.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if file.name == "gamedb.slt":
                caps = dict(db.execute("SELECT Id,MaxGiftCars FROM PlayerLevelDef"))
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='Rewards_DriverLevelv3'").fetchone():
                continue
            for level, order, row, car, label in db.execute("""
                SELECT r.DriverLevel,r.SortOrder,r.Id,r.RewardCarId,c.DisplayName
                FROM Rewards_DriverLevelv3 r LEFT JOIN Data_Car c ON c.Id=r.RewardCarId
                WHERE r.DriverLevel BETWEEN 1 AND 19"""):
                labels = names[int(label[2:]) & 0xffff]
                if len(labels) != 1:
                    raise ValueError(f"Missing or ambiguous English name for ID {car}")
                groups[level].append([order, row, car, next(iter(labels))])
    result = {i: [caps[i], sorted(groups[i])] for i in range(1, 20)}
    if any(not rows for cap, rows in result.values()):
        raise ValueError("Missing reward group")
    INDEX.write_text(json.dumps(result, indent=2), encoding="utf-8")

def compare(level, group, log, after):
    cap, rows = group
    keep, cut = rows[:cap], rows[cap:]
    order = keep[2::2][::-1] + keep[:1] + keep[1::2]
    print(f"{level:2} [{len(keep)}] " + " | ".join(f"{car} {name}" for _, _, car, name in order))
    if cut:
        print("  cut:", ", ".join(f"{car} {name}" for _, _, car, name in cut))
    if not log:
        return
    names = {name: car for _, _, car, name in rows}
    pos = {row[2]: i for i, row in enumerate(order)}
    hits = []
    for i, line in enumerate(log, 1):
        if i <= after:
            continue
        car = names.get(line.partition("] String: ")[2])
        if car is not None and (not hits or hits[-1][1] != car):
            hits.append((i, car))
    seen = {car for _, car in hits}
    missing = [car for car in pos if car not in seen]
    extra = sorted(seen - pos.keys())
    path = [pos.get(car, -1) for _, car in hits]
    sweep = list(range(len(order)//2, -1, -1)) + list(range(1, len(order)))
    matched = any(path[i:i + len(sweep)] == sweep for i in range(len(path)))
    print("  line/id:", " ".join(f"{i}/{car}" for i, car in hits) or "none")
    print(f"  missing={missing} cutHits={extra} centre-left-right sweep={matched}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("levels", type=int, nargs="*", choices=range(1, 20))
    parser.add_argument("--data", type=Path, help="refresh private name index from supplied PFP4 data root")
    parser.add_argument("--log", type=Path, help="English runtime log with --fm4_log_strings=true")
    parser.add_argument("--after", type=int, default=0, help="ignore lines through this number")
    args = parser.parse_args()
    if args.data:
        if not (args.data / "pfp4/modes/vanilla/gamedb.slt").is_file():
            print("SKIP: no local Vanilla cache")
            return
        build(args.data)
    if not INDEX.is_file():
        print("SKIP: supply --data once for the local English catalogue")
        return
    groups = json.loads(INDEX.read_text(encoding="utf-8"))
    log = args.log.read_text(encoding="utf-8", errors="replace").splitlines() if args.log else None
    for level in args.levels or range(1, 20):
        compare(level, groups[str(level)], log, args.after)

if __name__ == "__main__":
    main()
