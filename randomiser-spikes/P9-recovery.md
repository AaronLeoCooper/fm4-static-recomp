# P9 · Selected saves and interrupted rewards

**Keep the backup root and the selected save together through the picker.**
The detached Windows test imported a selected career with its original history
through Launcher.Core. The existing picker path still omits the root file.
An offline recovery model also passed the interruption tests below. It needs
independent observations from a reloaded career before it can confirm a grant.
No launcher, game, or installed profile was changed.

## Selected-save import

[P3](P3-persistence.md) found that an unstamped backup becomes one XUID path
when selected in [MainWindow.Profiles.cs](../launcher/Fm4StaticRecomp.Launcher/MainWindow.Profiles.cs).
[ProfileStore.Import](../launcher/Fm4StaticRecomp.Launcher.Core/Profiles/ProfileStore.cs)
can copy loose user files if it receives a user folder. Passing an entire shared
folder would also bring unrelated files and can fail with multiple careers.

[The probe](p9_import.ps1) used the checkout's Release Launcher.Core DLL and
its real backup, candidate discovery and import methods. It simulated the
picker decision. It ran once with synthetic saves and again with a private
copy of the stock 1.0 `secondPicker` XUID. Both runs used synthetic history.

1. For a known closed fixture, record the selected XUID and SHA-256 of
   `user/randomiser.toml`, `ForzaProfile` and `PlayerDatabase` in an experimental
   backup manifest. Use the core ZIP writer and extract into a fresh folder.
2. Keep the explicit root with the selected candidate. Stage only that XUID
   and its root history in a fresh directory outside the profile store.
   Check the staged files against the supplied manifest before importing.
3. Pass the staged folder to the core. Check the resulting sign-in XUID,
   every copied file and the exact history. Exclude the backup manifest,
   unrelated loose files and other careers.

| Test | Result in each run |
|---|---|
| Pass the sole XUID directly, as in the existing picker | Root history omitted |
| Stage the sole selection and its history | History retained, all 13 files of the private career matched |
| Two candidates with identical save bytes | Each imported with its own matching binding, both cross-selections refused |
| Same destination name on successive imports | Separate profile IDs, first copy intact |
| One-byte change, truncation or omission of each of the four bound files including the manifest | All 12 refused before creating a profile |

The runtime XUID is shared across many profiles. A name or XUID alone cannot
associate a backup with a career. These checks detect accidental mismatches
at **one backup instant**. They do not prove that a history was correct before
the backup or that two byte-identical clones have the same history. Generate
the binding only from an already reconciled, closed snapshot. Treat an absent
or mismatched binding as unresolved for Randomiser restore. A normal legacy
save has no such requirement for Standard import.

The experiment covers only plain directories under the probe's own root.
It stages a single selected save from an unstamped backup. Preserve the
existing whole-profile path for stamped profiles. Alias handling, untrusted
archives, full history schema validation and interrupted publication of a
launcher profile remain outside this test.

## What changed on disk

Two read-only tests compared the private [P0](P0-f40.md), [P1](P1-content.md)
and [P3](P3-persistence.md) archives. These compare file bytes and use earlier
gameplay observations to label the outcomes. They do not decode saves.

| Private state under `.local/randomiser/live` | ForzaProfile | PlayerDatabase |
|---|---|---|
| `snapshots/firstPicker` vs `pendingSame` and `pendingFiat` | Same | Same |
| `snapshots/secondPicker` vs `pinnedThree` | Same | Same |
| Before and after F40, then Civic or 240SX on separate branches | Changed | Changed |
| `snapshots/civic` vs the garage-confirmed `disc2Civic` run | Changed | Same |

The last comparison shows why a single changed file cannot diagnose an
interrupted save. The first shows why a pair of identical file hashes cannot
recover a displayed list. Preserve the actual offer in a separate record.

## Recovery decision

The [model](p9_recovery.py) wraps a [P4](P4-draws.md) pending driver reward.
It assumes a known career, a reliable last-rewarded index, a complete garage
before acceptance and after restart, and no other transactions between them.
Treat an unverified reload as missing evidence. These inputs are simulated.
The [P5 popup](P5-claim.md) supplies only the candidate selection.

| Observations after reload | Action |
|---|---|
| Same reward and order, previous reward still last paid, same garage counts | Clear stale acceptance and retry the same offer. Permit a different choice. |
| Last paid advanced exactly to this reward, one extra copy of the accepted model, all other counts unchanged, no picker or next picker | Mark claimed once. Leave the draw and reservations untouched. |
| Missing evidence, missing required content, conflicting counts or progress, changed order, or lost selection after the game advanced | Keep the pending record and block automatic advancement. Recover the matching backup or obtain stronger evidence. |

Six synthetic tests include an already-owned model, changed choice after
rollback, an interrupted publish at each of first display, acceptance and
confirmation, plus damaged and unknown records. The test flushes a temporary
file in the same directory and injects a failure at replacement. The previous
record survived every failed replacement. With no previous record the failure
left no published file, so first display must wait for a successful write.
The experiment did not interrupt FM4, emulate power loss or make two stores
atomic. The next live check needs a reliable garage count and reward
observation after restart, including when the same model was already owned.
The separate [post-race replay](P5-race.md) verified the retry branch
with a real pre-write snapshot and a different selection after restart.
It did not extract a general last-paid index or test duplicate ownership live.

## Replay

From the repository root with Python 3.10+ and PowerShell 7 on Windows,
after a Release build of Launcher.Core, run

```powershell
pwsh -NoProfile -File randomiser-spikes/p9_import.ps1 -Synthetic
pwsh -NoProfile -File randomiser-spikes/p9_import.ps1
python -B -m unittest discover -s randomiser-spikes -p test_p9_recovery.py -v
```

Both import runs and all eight Python tests passed here. Without the private
save the importer uses a synthetic fixture. Missing archive comparisons skip.
Each import run creates a new ignored folder under `.local/randomiser/p9`.
