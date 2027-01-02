# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""P4 scratch model. All inputs are synthetic, including the screen widths."""

import json
from dataclasses import dataclass, replace
from hashlib import sha256
from struct import pack
from zlib import crc32

VERSION = b"P4-v1\0"

def rank(seed, reward, car):
    prefix = VERSION + pack(">I", len(seed)) + seed
    return sha256(prefix + pack(">II", reward, car)).digest(), car

def draw(seed, reward, width, pool, used):
    if not 1 <= width <= len(pool):
        raise ValueError("cannot fill a unique offer")
    ranked = sorted(pool, key=lambda car: rank(seed, reward, car))
    fresh = [car for car in ranked if car not in used][:width]
    if len(fresh) == width:
        return tuple(fresh), used.union(fresh)

    # At the boundary, the fresh picks finish the old cycle. Exclude those
    # picks from the refill on this screen, even if they rank first.
    refill = [car for car in ranked if car in used][:width - len(fresh)]
    return tuple(fresh + refill), frozenset(refill)

@dataclass(frozen=True)
class Offer:
    cars: tuple[int, ...]
    displayed: bool

@dataclass(frozen=True)
class Run:
    seed: bytes
    used: frozenset[int] = frozenset()
    history: tuple[Offer, ...] = ()
    pending: bool = False

    @classmethod
    def enter(cls, profile_name):
        seed = profile_name.strip().encode("utf-8")
        if not seed:
            raise ValueError("empty seed")
        return cls(seed)

    def snapshot(self):
        """Synthetic round trip only. This is separate from the game's save format."""
        payload = json.dumps({
            "seed": self.seed.decode("utf-8"),
            "used": sorted(self.used),
            "history": [(o.cars, o.displayed) for o in self.history],
            "pending": self.pending,
        }).encode("utf-8")
        return VERSION + pack(">I", crc32(payload)) + payload

    @classmethod
    def restore(cls, data):
        if not data.startswith(VERSION):
            raise ValueError("unknown snapshot version")
        checksum = data[len(VERSION):len(VERSION) + 4]
        payload = data[len(VERSION) + 4:]
        if checksum != pack(">I", crc32(payload)):
            raise ValueError("damaged snapshot")
        fields = json.loads(payload)
        history = tuple(Offer(tuple(cars), shown) for cars, shown in fields["history"])
        return cls(fields["seed"].encode("utf-8"), frozenset(fields["used"]),
                   history, fields["pending"])

    def _check_pending(self, installed):
        if not self.pending:
            raise ValueError("no pending offer")
        missing = set(self.history[-1].cars).difference(installed)
        if missing:
            raise ValueError(f"restore content for car IDs {sorted(missing)}")

    def show(self, reward, widths, installed, starters, *, reserve_skipped=False):
        """Return a new state to persist before presentation. No garage writes."""
        pool = frozenset(installed)
        if self.pending:
            self._check_pending(pool)
            if reward != len(self.history) - 1:
                raise ValueError("finish pending offer first")
            return self

        if not len(self.history) <= reward < len(widths):
            raise ValueError("past or unknown reward")
        # A multi-level race can enqueue several screens. Only a known mode
        # transition or a skipped intro authorizes replaying missed draws.
        if reward > len(self.history) and not reserve_skipped:
            raise ValueError("earlier reward still due")
        history = list(self.history)
        used = self.used
        # Simulate earlier skipped screens, including a skipped starter.
        for i in range(len(history), reward + 1):
            eligible = pool.intersection(starters) if i == 0 else pool
            cars, used = draw(self.seed, i, widths[i], eligible, used)
            history.append(Offer(cars, displayed=(i == reward)))
        return replace(self, used=used, history=tuple(history), pending=True)

    def claim(self, car, installed):
        self._check_pending(installed)
        if car not in self.history[-1].cars:
            raise ValueError("car was not offered")
        return replace(self, pending=False)
