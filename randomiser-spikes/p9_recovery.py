# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
"""Offline experiment for one P4 driver reward. No guest save parsing or writes."""
import json
import os
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from p4_draws import Run


@dataclass(frozen=True)
class Reload:
    """Observations after a successful reload of the same isolated career."""
    rewarded_through: int
    garage: tuple[int, ...]  # One ID per owned instance, including duplicates.
    picker: tuple[int, tuple[int, ...]] | None


@dataclass(frozen=True)
class Trial:
    run: Run
    before: tuple[int, ...]
    selected: int | None = None

    def __post_init__(self):
        if len(self.run.history) < 2 or not self.run.history[-1].displayed:
            raise ValueError("expected a displayed driver reward")
        if self.selected is not None and self.selected not in self.run.history[-1].cars:
            raise ValueError("selection outside the offer")
        if not self.run.pending and self.selected is None:
            raise ValueError("no accepted selection")

    def accept(self, model: int):
        if not self.run.pending or self.selected is not None:
            raise ValueError("acceptance already recorded")
        if type(model) is not int:
            raise ValueError("expected model ID")
        return replace(self, selected=model)

    def reconcile(self, reload: Reload | None, installed):
        """Caller must supply independent, complete observations or None."""
        if not self.run.pending:
            return self
        if reload is None:
            raise ValueError("need a verified reload")
        reward = len(self.run.history) - 1
        offer = self.run.history[-1].cars
        installed = frozenset(installed)
        if set(offer).difference(installed):
            raise ValueError("restore missing content")
        if (reload.rewarded_through == reward - 1 and reload.picker == (reward, offer)
                and Counter(reload.garage) == Counter(self.before)):
            # A rolled-back acceptance can be retried with a different selection.
            return replace(self, selected=None)
        if (self.selected is not None and reload.rewarded_through == reward
                and (reload.picker is None or reload.picker[0] == reward + 1)
                and Counter(reload.garage) == Counter((*self.before, self.selected))):
            return replace(self, run=self.run.claim(self.selected, installed))
        raise ValueError("ambiguous claim, preserve the pending record")

    def save(self, path: Path):
        """Test a same-directory publish. Only target the probe's private files."""
        body = json.dumps([self.run.snapshot().hex(), self.before, self.selected]).encode()
        with NamedTemporaryFile(dir=path.parent, delete=False) as staged:
            staged.write(b"P9-v1\n" + sha256(body).digest() + body)
            staged.flush()
            os.fsync(staged.fileno())
        os.replace(staged.name, path)

    @classmethod
    def load(cls, path: Path):
        data = path.read_bytes()
        if data[:6] != b"P9-v1\n" or data[6:38] != sha256(data[38:]).digest():
            raise ValueError("unknown or damaged trial")
        run, before, selected = json.loads(data[38:])
        return cls(Run.restore(bytes.fromhex(run)), tuple(before), selected)
