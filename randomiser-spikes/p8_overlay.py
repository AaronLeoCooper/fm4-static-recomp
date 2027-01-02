# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Stage the database layer of a private FM4 session. No game launch or save writes."""
import argparse
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import sqlite3
import stat

import p1_content as content
from p4_draws import draw

PRIVATE = Path(__file__).resolve().parents[1] / ".local/randomiser/p8"
DATABASE = Path("Media/db/gamedb.slt")
TABLE = "Rewards_DriverLevelv3"


def available(db, assets):
    # Conservatively omit flagged unicorns until their award path has been tested.
    rows = content.query(db, """
        SELECT Id, lower(MediaName) FROM Data_Car WHERE IsDrivable=1 AND IsUnicorn=0
    """)
    return {car for car, name in rows if name in assets and car not in (1215, 1346, 1372)}


def scan(game, title):
    """Read only the supplied game's assets and complete local marketplace packages."""
    assets = {name for archive in (game / "Media/cars").glob("*.zip")
              for name in content.archive_models(archive)}
    pool, patches = set(), []
    if title is not None:
        if title.name.lower() != "4d530910":
            raise ValueError("supply the FM4 content title folder")
        packages = content.check_packages(title)
        if packages != {p for p in (title / "00000002").iterdir() if p.is_dir()}:
            raise ValueError("incomplete content package")
        for package in sorted(packages):
            for archive in package.rglob("000?_pri_65.zip"):
                assets.update(content.archive_models(archive))
            loose = {p.stem.lower() for p in package.rglob("*.carbin")
                     if p.parent.parent.name.lower() == "cars" and
                     p.parent.name.lower() == p.stem.lower() and p.stat().st_size}
            for patch in sorted(package.rglob("*_merge.slt")):
                if content.query(patch, "SELECT 1 FROM sqlite_master WHERE name='PlayerLevelDef'"):
                    raise ValueError("patch overrides caps")
                if content.query(patch, "SELECT 1 FROM sqlite_master WHERE name='Data_Car'"):
                    pool.update(available(patch, loose))
                patches.extend(content.rewards(patch))
    pool.update(available(game / DATABASE, assets))
    return pool, patches


@dataclass(frozen=True)
class Group:
    width: int  # projected width before editing
    cars: tuple[int, ...]
    first_id: int
    step: int

    def rows(self, level):
        for i, car in enumerate(self.cars):
            yield level, (i + 1) * self.step, self.first_id + i, car


def schedule(base, pool, patches, start, through, seed, pin=None, reserved=()):
    """Project unseen draws. A supplied pending offer takes precedence over the new pool."""
    caps = dict(content.query(base, content.LIMITS))
    rows = content.rewards(base) + patches
    ids = {row for _, _, row, _ in rows}
    if len(ids) != len(rows):
        raise ValueError("existing reward row ID collision")
    if not seed.strip() or not 1 <= start <= through <= max(caps):
        raise ValueError("invalid seed or level range")
    next_id = max(ids, default=0) + 1
    used = frozenset(reserved)
    plan = {}
    for level in range(start, through + 1):
        width = min(caps[level], sum(g == level and car in pool for g, _, _, car in rows))
        if level == start and pin is not None:
            cars = tuple(pin)
            if not 1 <= len(cars) <= caps[level] or len(set(cars)) != len(cars):
                raise ValueError("invalid pending list")
            missing = set(cars) - pool
            if missing:
                raise ValueError(f"restore content for car IDs {sorted(missing)}")
            # Caller supplies the current cycle's reservations, including any prior claims.
            used = used.union(cars)
        else:
            cars, used = draw(seed.strip().encode("utf-8"), level, width, pool, used)
        first = min((order for g, order, _, _ in patches if g == level), default=1000)
        step = min(100, (first - 1) // len(cars))
        if step < 1 or next_id + len(cars) - 1 > 0x7fffffff:
            raise ValueError("no safe positive keys for this group")
        plan[level] = Group(width, cars, next_id, step)
        next_id += len(cars)
    return plan


def copy_game(game, root):
    """A disposable -GameRoot, without any links or a usable DB until publication."""
    if root.resolve().is_relative_to(game.resolve()) or not (game / "default.xex").is_file():
        raise ValueError("expected an independent extracted game root")

    def exclude(folder, names):
        for name in names:
            path = Path(folder) / name
            attrs = getattr(path.lstat(), "st_file_attributes", 0)
            if path.is_symlink() or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("unexpected link in game source")
        if Path(folder) == game / DATABASE.parent:
            return {DATABASE.name}
        return set()

    shutil.copytree(game, root, dirs_exist_ok=True, ignore=exclude, copy_function=shutil.copyfile)


def stage(base, session, plan, *, complete=False):
    """Publish only after commit and integrity check. Never replace a previous session."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", session) or not plan:
        raise ValueError("invalid session name or empty schedule")
    if any(base.parent.glob(base.name + "-*")):
        raise ValueError("expected a closed base without sidecars")
    root = PRIVATE / session
    if root.resolve() != root:
        raise ValueError("unexpected link in session path")
    root.mkdir(parents=True, exist_ok=False)
    if complete:
        copy_game(base.parents[2], root)
    target = root / DATABASE
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".part")
    if temp.exists() or target.exists():
        raise ValueError("unexpected database under destination")
    shutil.copyfile(base, temp)
    with closing(sqlite3.connect(temp)) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='trigger'").fetchone():
            raise ValueError("unexpected triggers")
        with db:
            for level, group in plan.items():
                if db.execute("UPDATE PlayerLevelDef SET MaxGiftCars=? WHERE Id=?",
                              (len(group.cars), level)).rowcount != 1:
                    raise ValueError("unknown level")
                db.execute(f"DELETE FROM {TABLE} WHERE DriverLevel=?", (level,))
                db.executemany(f"INSERT INTO {TABLE} (DriverLevel,SortOrder,Id,RewardCarId) "
                               "VALUES (?,?,?,?)", group.rows(level))
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("corrupt overlay")
    temp.rename(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--title", type=Path, help="optional 4D530910 marketplace folder")
    parser.add_argument("--session", required=True, help="fresh folder name under .local/randomiser/p8")
    parser.add_argument("--copy-game", action="store_true", help="also copy the game for -GameRoot")
    first = parser.add_mutually_exclusive_group(required=True)
    first.add_argument("--draw", type=int, help="first unseen level")
    first.add_argument("--pin", help="pending LEVEL=ID,ID,... in query order")
    parser.add_argument("--through", type=int, help="last consecutive level, inclusive")
    parser.add_argument("--reserved", type=int, nargs="+", default=[])
    parser.add_argument("--seed", default="P8")
    args = parser.parse_args()
    base = args.game / DATABASE
    try:
        pin, start = None, args.draw
        if args.pin is not None:
            level, ids = args.pin.split("=")
            start, pin = int(level), tuple(map(int, ids.split(",")))
        pool, patches = scan(args.game, args.title)
        plan = schedule(base, pool, patches, start, start if args.through is None else args.through,
                        args.seed, pin, args.reserved)
        print(f"{len(pool)} candidates, {len(patches)} patch rows")
        for level, group in plan.items():
            print(f"width={group.width} -> {len(group.cars)}  --pin {level}="
                  + ",".join(map(str, group.cars)))
        print(stage(base, args.session, plan, complete=args.copy_game))
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
