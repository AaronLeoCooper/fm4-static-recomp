# P8 · Private session database

**Rebuild the database for each launch from the unchanged mode and AI variant.**
Keep the ordered models and width of the pending offer. Allocate its row IDs
again against current content. One newly added patch took a row ID from the
previous generated schedule in this experiment.

## Offline Vanilla restart experiment

Used the private [P1 Vanilla fixture](P1-content.md) and separate physical
copies of selected marketplace packages and headers. No Disc 2 packs were
included in this subset test. The base, patches and save were never edited.
Seed `P8-3` deliberately exercises a removable model and a new future choice.
The first draw starts at 10 with no prior reservations. Replays supply
the first ordered list as the pending offer. Level 11 is a projection.

| Packages by merge number | Candidates | Unedited width at 10 | Generated 10 in query order | Generated 11 |
|---|---:|---:|---|---|
| 32000 | 322 | 3 | 1042, 1463, 515 | 326, 1334, 1037, 1467 |
| Add 23000 and 28000 | 355 | 5 | 1042, 1463, 515 | 326, 1334, 1037, **1285** |
| Remove 32000 | 345 | 5 | Blocked before staging, missing 1463 | No output |
| Restore 32000 | 355 | 5 | 1042, 1463, 515 | 326, 1334, 1037, **1285** |

Patch 28000 adds a level 10 choice at sort key 1500 ahead of two original
choices. It uses row **226**. The first session allocated 220–226 across
levels 10–11. Regenerating those rows as **227–233** kept all three saved
choices in slots 1–3 with sort keys 100, 200 and 300. The cap stayed at three.
The next draw included 1285 from patch 23000. Both sessions with all three
packages produced byte-identical databases after restoration.

With **all 20 packages**, the scanner found 676 candidates and 30 additional
reward rows. The level 1–50 run generated 216 distinct choices, using row IDs
234–449. Each projected merged list matched its schedule after filtering,
sorting and applying the cap. Integrity checks passed. The schema, every
unrelated table, XP and untouched levels compared equal to the source for
all four successful Vanilla outputs. The fixture base and all 16 original
merge files matched their SHA-256 manifest.

## Stock 1.0 checks

On the extracted stock database, adding four Disc 2 packages increased
the candidate pool from 307 to 483. The projected level 2 width grew from
three to five. Pinning 1282, 1395, 1110 held it at three in both outputs.
The level 3 draw changed from 1305, 1363, 1100, 1115 to 419, 287, 428, 1291,
1305. A separate pending list of 300, 1395, 1110 worked with the packs,
failed without them with missing ID 300, and reproduced the identical
database hash after restoration.

In the private 1.0 `runs/pin` session, the complete game copy opened
`secondPicker` at level 2 with cap 3, ordered IDs 1282, 1395, 1110.
Closed without choosing and copied the XUID to `runs/pinAdded` with
the four Disc 2 packages, regenerated database and fresh cache.
The same ordered IDs and cap returned. Both focus sweeps were 1282,
1110, 1282, 1395. The Miata, 240SX and MR2 appeared left to right.

The complete Disc 1 copy had the same 4,062 relative filenames and file
sizes as its source, no reparse points, single links and the same generated
database hash as the standalone layer. The generated databases retained
their original file sizes in these trials.

## Live Vanilla check

The private 1.0 Release diagnostic used a complete `--copy-game` Vanilla
standard AI copy and the accelerated [P7](P7-live.md) native10 checkpoint.
Only the packages under test were supplied. The base came from the
unchanged fixture each time. Between runs the database layer was copied
into the disposable game root with FM4 closed. Each launch had a separate
user copy and empty cache. No historical rollbacks were used.

1. With 32000, `runs/vanFirst` reported 1042, 1463, 515 before scrolling.
   In left-to-right screen order these were Pacer X, Skyline 2000GT-R
   and the Zakspeed Viper. Closed without a claim.
2. Passed those three logged IDs as the pin to the helper. Adding 23000
   and 28000 kept the order and cap. Omitting 32000 failed preflight
   before creating a session directory. Restoring it regenerated the same
   SHA-256 as the added-content run. The missing-content check ran outside
   the launcher. No game ran with a missing required model.
3. With the added packages and the unclaimed XUID, `runs/vanAdded` returned
   the same three IDs with cap 3. Both sweeps gave 1042 → 515 → 1042 → 1463.
   Selected the Viper. The diagnostic reported acceptance of 1463, the
   eleventh thumbnail appeared and the next offer contained 326, 1334,
   1037, **1285**. The rightmost car was the newly available Pontiac GTO.
4. After normal close, `runs/vanRestored` used the saved XUID and the
   regenerated layer. The same four IDs appeared at level 11. No second
   level 10 appeared. The queue was left pending. The run verified saved
   progression, without inspecting Viper ownership in My Cars.

All 16,300 original Vanilla fixture files passed SHA-256 verification after
the runs. The databases stayed at 6,500,352 bytes stock and 6,780,928 Vanilla.
The SDK's `rex/filesystem/content_override.h` limits `SetContentOverride`
to read-only opens with identical sizes. See [mixer_options.cpp](../src/mixer_options.cpp)
for an example. A future implementation must check the actual loaded result
and handle size changes or unsupported opens.

## Replay

[p8_overlay.py](p8_overlay.py) reads a closed, pristine game and optional
marketplace tree. Supply only a matching private fixture. Run from the
checkout and choose a fresh session name each time.

```powershell
python -B -m unittest discover -s randomiser-spikes -p test_p8_overlay.py
$probe = 'randomiser-spikes/p8_overlay.py'
$private = '.local/randomiser'
$game = "$private/content/vanilla/game"
$sets = "$private/p8/title-sets"
python -B $probe --game $game --title "$sets/first/4D530910" --session drawA --seed P8-3 --draw 10 --through 11
python -B $probe --game $game --title "$sets/added/4D530910" --session drawB --seed P8-3 --pin 10=1042,1463,515 --through 11
# Expected refusal with the required package missing
python -B $probe --game $game --title "$sets/lost/4D530910" --session drawC --seed P8-3 --pin 10=1042,1463,515 --through 11
# Fresh stock Disc 1 game copy for a private session
python -B $probe --game ../extracted/fm4 --session discA --pin 2=1282,1395,1110 --through 3 --copy-game
```

The local title sets are ignored, as are all databases, binaries and captures.
Each title set contains `00000002` packages and matching `Headers/00000002`
entries from the copied Vanilla content. A fresh checkout needs equivalent
private files. Without `--copy-game`, the output is a database layer only.
With it, the result is a disposable `-GameRoot` under `.local/randomiser/p8/<session>`.
Keep state, content and caches separate. Use the same packages for the scan
and the launch. Launch only after successful publication. A failed copy can
leave a partial directory that cannot be reused by the helper.

## Interpretation

Nine synthetic tests cover asset and header checks, pending lists, reservations,
key allocation, isolation and an interruption immediately before publication.
[P1](p1_content.py) provides the asset checks. Drivable, unflagged cars with a
main model are candidates. The placeholder and Autovista-only models are
excluded. The conservative flag filter also excludes locked stock unicorns.
Actual awardability of every candidate remains open.

The helper uses [P4](p4_draws.py) draws. Pass earlier current-cycle IDs with
`--reserved`. The spike assumes the pinned screen fits a single cycle. It
does not persist history, change the launcher or infer a saved claim. A
missing-model refusal here is a preflight result. For the separate live
save timing experiment see [P5 race](P5-race.md).
