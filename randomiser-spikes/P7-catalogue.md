# P7 · Vanilla reward catalogue

**Status** — Mapped all 92 pre-cap English model lookups from cached Vanilla
reward groups 1 through 19 and local string tables. The comparison helper passed
offline checks. [P7-live](P7-live.md) records actual milestone results. This
analysis used neither the running fixture nor player saves.

## Quick reference

Assume all content is present. The five positions from left to right should
follow candidate ranks 5, 3, 1, 2, 4. Check the centre first, tap left twice
to the edge, then right four times. Capture the centre and both ends. An
animation or repeated lookup can obscure a step, so use short separate taps.

| Group | Left | One left | Centre | One right | Right | Expected exclusions |
|---|---|---|---|---|---|---|
| 5 | 1354 Nova SS | 1355 Mustang | 1093 Corvette | 1283 Thunderbird | 1285 GTO | None |
| 10 | 1325 Giulietta | 1221 Mazdaspeed 3 | 1077 Scirocco GT | 1424 Veloster | 1203 RCZ | 1349 Clubman |
| 19 | 1201 Mugen Civic | 1231 Golf R | 1399 Focus ST | 1216 RS3 | 1086 Focus RS | 1204 Mégane, 1227 Leon, 1428 Scirocco R |

These are predictions from the original group numbers and [P1's projections](P1-remap.md).
Group 19 has a tie at 900. Row 220 before row 224 reproduces the projected
order, but it is only one tie example.

## Compare an English trace

Use [p7_catalogue.py](p7_catalogue.py) from the checkout. Supply the local
installation's data directory once, and again after a content or version change.
The first command reads the Vanilla cache, the installed English car table
and DLC English tables. It uses the Windows LZX decoder for method 21 ZIP
members, checks their CRCs, and keeps the lookup index under ignored
`.local/randomiser/catalogue`. No game data is included with the helper.

```powershell
# Set $dataRoot to the local launcher data directory containing pfp4.
python -B randomiser-spikes/p7_catalogue.py --data "$dataRoot"
python -B randomiser-spikes/p7_catalogue.py 5 10 19
# Set $log to a private runtime log and record the line count before the offer.
$startLine = (Get-Content -LiteralPath $log | Measure-Object).Count
# After traversing the picker, check the group just visited.
python -B randomiser-spikes/p7_catalogue.py 10 --log $log --after $startLine
```

Use `--fm4_log_strings=true`. An exact hit is a whole English display-name
lookup. The script reports line number and car ID for successive distinct
matches, missing expected IDs and hits on candidates predicted to be cut.
The sweep flag tests for centre → far left → far right, one step at a time.
It can be false when the game suppresses repeated strings. Leave the leftmost
choice visible for over a second before reversing direction. A category can
load ahead of the picker and a car can also be named during colour selection.
Take captures to establish which screen produced the hits. The script does
not infer a claim, or infer absence from a missing lookup alone.

## Navigation through 19

The full-content model predicts 87 slots. Each group sorts by `SortOrder`
then row ID, takes up to `MaxGiftCars`, and lays out ranks around the centre.
The table shows predicted visible IDs for comparison with the running game.
Group 15 also drops a candidate, ID 1443.

| Group | Width | Centre model | Left to right |
|---|---:|---|---|
| 1 | 7 | Punto Evo | 1047, 1082, 1374, 1257, 1261, 1037, 1061 |
| 2 | 5 | MX-5 Miata | 353, 1395, 1110, 1282, 300 |
| 3 | 5 | 2002 Turbo | 343, 1150, 1269, 1042, 330 |
| 4 | 5 | MiTo | 1092, 1085, 1080, 1223, 1263 |
| 5 | 5 | Corvette | 1354, 1355, 1093, 1283, 1285 |
| 6 | 5 | Mustang Boss 429 | 1280, 1337, 404, 290, 1267 |
| 7 | 3 | Sprinter Trueno | 1297, 455, 439 |
| 8 | 3 | Mustang Mach 1 | 1353, 1320, 1278 |
| 9 | 5 | Chevelle SS | 1352, 1336, 299, 1309, 1331 |
| 10 | 5 | Scirocco GT | 1325, 1221, 1077, 1424, 1203 |
| 11 | 5 | Delta Integrale | 634, 1272, 323, 1034, 1295 |
| 12 | 3 | M3 | 1293, 642, 1296 |
| 13 | 5 | Q7 | 1094, 1048, 1053, 1256, 1052 |
| 14 | 5 | Integra Type-R | 398, 327, 370, 441, 1273 |
| 15 | 5 | Nova SS 396 | 1333, 312, 1429, 1277, 1332 |
| 16 | 3 | Miura | 1318, 637, 1279 |
| 17 | 3 | Elise | 451, 331, 487 |
| 18 | 5 | Lancer Evolution X | 1323, 375, 1009, 1060, 363 |
| 19 | 5 | Focus ST | 1201, 1231, 1399, 1216, 1086 |

## Trigger and verification limits

The [P0 control](P0-f40.md) queued two actual driver-level rewards after a
scoring race when the thresholds were 5 and 10 XP. An eighth-place finish
gave no XP despite the attempted scoring tweak. For a diagnostic run through
19, using five times the group number puts group 19 at 95 and leaves group
20 at 231,000. Keep reward rows, caps and group numbers intact. Use the Ka's
actual class in Vanilla, which can differ from stock. A private one-lap
eligible race with positive XP avoids the failed eighth-place path. These
thresholds test reward issuance under acceleration. Ordinary pacing requires
an independent run.

All 92 candidates had distinct non-empty English names for this installation.
The helper matched 19 synthetic complete sweeps and rejected incomplete
sweeps with a cut candidate in groups 10, 15 and 19. On archived stock logs,
it found the original Punto on the relevant pending screen, flagged the
missing Punto in the F40 substitution run, and found the three expected
lookups in the deliberately capped group 2 run. No live traces were needed
for these offline checks.

## Optional native level 10 priority replay

The private helper in `.local/randomiser/content/native_priority.py` replays a
copy of the unclaimed `p7/snapshots/native10` checkpoint. The snapshot has
21 files, including ten thumbnails. Only the base level 10 rewards change
relative to the accelerated run. The cap remains five, and the patch keys
start at 1500. No projection or new race is needed.

The [live run](P7-live.md) has finished and the original fixture is restored.
These commands describe the private test while the accelerated setup was active.
They require a newly staged fixture and all FM4 sessions closed.

```powershell
$priority = '.local/randomiser/content/native_priority.py'
python -B $priority check
python -B $priority apply
# Keep the rollback token, run the private P7 session, then close FM4.
python -B .local/randomiser/content/diagnose.py rollback TOKEN
```

The check verifies the accelerated database against a reconstruction from
the pristine Vanilla baseline, the private fixture index, the original merge
databases, standard AI tunables and the named snapshot. Apply copies the
database and snapshot first, exchanges them using `diagnose.swap`, and
archives the previous cache so FM4 starts a new one. The printed token
restores the preceding database, save and cache. Roll it back before using
the original P7 tokens.

The replacement rows use IDs 11, 62, 113, 234 and 235 with keys 100 through
500 in increments of 100. If those five keys win, expect the following.

| Left | One left | Centre | One right | Right |
|---|---|---|---|---|
| 255 Ferrari 512 TR | 325 Diablo SV | 1448 smart fortwo | 333 Enzo | 254 Ferrari 360 Modena |

The regular queue script expects the original Scirocco GT. Use individual
taps for this variant. The diagnostic self-test ran only in memory, checked
unchanged non-reward data and non-level-10 rewards, and rejected a changed
cap and an unaccelerated database. The snapshot shape was checked separately.
No live session or active fixture changes were part of this offline check.
