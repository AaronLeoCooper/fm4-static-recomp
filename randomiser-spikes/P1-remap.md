# P1 fallback — project a Vanilla reward group onto group 2

**Status** — All three projected groups tested live in isolated Vanilla. The observations and test limitations are below.

The question is whether a pending group 2 offer re-evaluates merged rows from
the Vanilla base and DLC databases. To isolate this, exchange only
`DriverLevel` values 2 and 5, 10 or 19 on pristine database copies. Keep the
row IDs, car IDs, sort keys, XP and caps intact. A projected offer tests the
query at group 2. Reaching the original group in an unmodified career remains
a separate check.

## How to run the fallback

Use the ignored `.local/randomiser/content/remap.py` from the checkout with
Python 3.11+. The live coordinator first stages the intended pending group 2
checkpoint separately. The harness operates only on the private Vanilla database
files and cache. It neither reads nor restores save files.

```powershell
$remap = '.local/randomiser/content/remap.py'
python -B $remap status
python -B $remap apply 10
# Keep the printed token. Run and close the isolated game before rollback.
python -B $remap rollback TOKEN
python -B $remap status
```

Apply and rollback both require FM4 to be closed. Use one projection at a
time. Roll back **before** switching save checkpoints, changing XP or F40
variants, or touching other caches. If a run changes its save, have the live
coordinator restore the intended checkpoint separately. Each apply needs a
pristine database set matching the original private fixture. The status check
verifies that condition and should succeed again after rollback.

## Probes

Group 2 and every projected group have a configured cap of five. Test **10**
first because that one run probes merging, ordering and the cap. Record
the centre choice and both ends. The IDs below follow ascending sort key,
with row ID used for reporting ties only.

| Apply | Patches exchanged with the base | Group 2 car IDs before the cap |
|---|---|---|
| 5 | 23000 | 1093, 1283, 1355, 1285, 1354 |
| 10 | 23000 and 28000 | 1077, 1424, 1221, 1203, 1325, 1349 |
| 19 | 23552000 | 1399, 1216, 1231, 1086, 1201, 1204, 1227, 1428 |

- Group 5 supplies two base cars and three DLC cars. All five fit.
- Group 10 supplies three base and three DLC candidates. If FM4 sorts the
  whole merged list before taking five and alternates out from the centre,
  the left-to-right IDs should be **1325, 1221, 1077, 1424, 1203**. ID 1349
  would be absent. A base-only screen would show three options.
- Group 19 has two candidates at sort key 900. See which of 1399 and 1216
  starts in the centre. Reopen the same pre-claim checkpoint to test stability.
  A single observation cannot establish the game's general tie-breaking rule.

## Offline verification

`python -B .local/randomiser/content/remap.py selftest` created independent
copies of the private base and 16 merge databases. Only the base and affected
patches receive a SQL update. Each update checked the entire reward table
against the intended two-way level exchange and ran SQLite integrity checks.
The group 5, 10 and 19 trials moved 10, 11 and 13 rows respectively.

Each test verified all 17 original database hashes after rollback. Cache
checks covered absence, nested files, an empty directory and a generated
replacement. A simulated exception after the seventh rename in group 10
restored the original files and cache. The harness archives the displaced
database files and new cache under `.local/randomiser/content/remaps`.
It can undo caught rename failures. A process or machine crash during the
multi-file exchange may require manual recovery from that directory.

## Live Vanilla results · 1.0, standard AI

The private Vanilla run started from stock firstPicker and claimed the F40. Its own pending second reward then served as the common test point. Restored the pristine Vanilla DB before the projections. Each projection starts with a new cache. The first launch with no projection gave the five expected Level 2 cars. Captures are in content/vanilla/state/shots, and each probe preserved a local log of selected names. No XP changes were active in Vanilla.

| Source group at level 2 | Observed left to right | Result |
|---|---|---|
| 10 | Giulietta, Mazdaspeed 3, Scirocco GT, Veloster Turbo, RCZ | Both patches contributed cars. The Clubman was cut. The actual five match the sort-then-cap prediction. |
| 19 | Mugen Civic Type-R, Golf R, Focus ST, RS3 Sportback, Focus RS | Both key-900 cars survived. A second launch gave the same Focus ST at centre and RS3 one step right. This matches row ID order in this example only. |
| 5 without 23000 | Corvette, Thunderbird | Two base cars. Parked only the private pack and header outside the user directory while the game was closed. |
| 5 with 23000 | Nova SS, Mustang GT Coupe, Corvette, Thunderbird, Pontiac GTO | Restored the package and header with a fresh cache. All three extra cars appeared. Selected and confirmed the GTO. |

The UI retained the Level 2 category throughout these tests. The launch-to-launch changes demonstrate the dependence on the currently merged table. No claim about reaching the original milestones through ordinary play follows from the projection.

The claimed DLC Pontiac GTO survived restart with all original Vanilla databases restored. It showed beside the F40 in the garage. The private package and header were restored before claiming.

## Can a generated base table win against the merged rows?

**Yes in this projection.** Repeated the group 10 → 2 projection on standard AI after the Harder AI claim. Compared with the original projection, only the base reward list was changed. Retained the three row IDs 11, 62 and 113, added 234 and 235 above the largest observed reward row ID, and assigned these five cars ascending keys 100, 200, 300, 400, 500. All three projected DLC reward rows remained in place, starting at key 1500. The cap was still five.

| Key | Car ID | Visible result |
|---|---|---|
| 100 | 1448 | smart fortwo, centre |
| 200 | 333 | Enzo Ferrari, one right |
| 300 | 325 | Diablo SV, one left |
| 400 | 254 | 360 Modena, two right |
| 500 | 255 | 512 TR, two left |

All five appeared and none of the three patch candidates took a slot. The centre car is an installed model from patch 32000, referenced by a base reward row. It was selected and confirmed. See priority, priorityRight and smartClaim. This isolates the effect of the base schedule **within a projected group**. The projection itself changes patch group numbers to make the test reachable. The [P7 follow-up](P7-live.md) reproduced this result at actual level 10 with untouched patches.

On the next boot with all original Vanilla databases restored, My Cars contained the smart fortwo (F 200) beside the Ka and the F40 earned with Harder AI. See reloadSmartCar and harderF40Reload. The lower keys controlled presentation and the selected DLC model was granted and persisted. No runtime code changes were involved.
