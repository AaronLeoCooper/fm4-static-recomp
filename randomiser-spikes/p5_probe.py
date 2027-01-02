# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Install or remove the optional stock reward trace. Does not build or run FM4."""
import argparse
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/game_hooks.cpp"
PRIVATE = ROOT / ".local/randomiser/p5"
BACKUP = PRIVATE / "clean.cpp"

def instrument(data: bytes) -> bytes:
    # Preserve the original line endings and binary NUL in the existing source.
    eol = b"\r\n" if b"\r\n" in data else b"\n"
    before = (
        (b"void Fm4CarPickerScene(PPCRegister& r3) {", b'#include "../randomiser-spikes/p5_probe.inc"'),
        (b"  g_replay_theater.store(flow == 24", b"  ProbeScenes(base, r3.u32, flow);"),
        (b"  // EXIT TO DESKTOP, its question", b"  ProbeLookup(base, r1.u32, r3.u32, r4.u32, uint32_t(ctx.lr));"),
        (b"  return fm4_static_recomp::main_menu::ScreenAnswer", b'  if (!ProbeConfig().ids.empty()) REXLOG_INFO("P5 answer screen={:08X} action={:08X}", r3.u32, r4.u32);'),
        (b"  SetThumbnailRender(true);", b'  if (!ProbeConfig().ids.empty()) REXLOG_INFO("P5 thumbnail start");'),
        (b"  SetThumbnailRender(false);", b'  if (!ProbeConfig().ids.empty()) REXLOG_INFO("P5 thumbnail end");'),
    )
    for target, insertion in before:
        if data.count(target) != 1 or insertion in data:
            raise SystemExit("Unexpected source version or probe already installed.")
        data = data.replace(target, insertion + eol + target)
    return data

def prepare_models() -> None:
    database = (ROOT.parent / "extracted/fm4/Media/db/gamedb.slt").resolve()
    with sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        rows = list(db.execute("""
            SELECT Id, DisplayName, ModelShort FROM Data_Car
            WHERE Id = 340 OR Id IN (
                SELECT RewardCarId FROM Rewards_DriverLevelv3 WHERE DriverLevel IN (1, 2)
            )
        """))
    with (PRIVATE / "models.txt").open("w", encoding="ascii") as out:
        for model, long_name, short_name in rows:
            print(model, int(long_name[2:]), int(short_name[2:]), file=out)

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "check", "restore"))
    args = parser.parse_args()
    source = SOURCE.read_bytes()
    if args.action == "install":
        patched = instrument(source)
        PRIVATE.mkdir(exist_ok=True, parents=True)
        if BACKUP.exists() and BACKUP.read_bytes() != source:
            raise SystemExit("A backup from different source already exists. Preserve it first.")
        prepare_models()
        BACKUP.write_bytes(source)
        SOURCE.write_bytes(patched)
    else:
        original = BACKUP.read_bytes()
        if source != instrument(original):
            raise SystemExit("Source changed since installation. Refusing to overwrite it.")
        if args.action == "restore":
            SOURCE.write_bytes(original)
    print(f"Probe {args.action} OK")

if __name__ == "__main__":
    main()
