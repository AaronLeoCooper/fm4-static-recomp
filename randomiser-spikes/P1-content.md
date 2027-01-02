# P1 — Installed content and reward selection

**Status** — Stock Disc 2 filtering, a Civic claim and reload, and the group 1 cap passed. Vanilla projections confirmed merged DLC choices and sorting before the cap.

**Decision** — Prototype a private base database with enough rows to fill each screen, using distinct sort keys below all observed competing patch keys. Confirmed for five slots against three competing patch rows in [the projected test](P1-remap.md). Count available choices before the edit, apply the cap and pin the exact ordered IDs on first display. See [P5](P5-hooks.md) for observing a ready offer and [P7](P7-live.md) for the actual level 10 test.

## Reproduce the offline check

From the checkout with Python 3.10 or later, use [p1_content.py](p1_content.py).
It reads SQLite files and package metadata without extracting anything. Omit
`--title` or `--pfp` to skip either optional comparison.

```powershell
# Set $dataRoot to the local launcher data directory containing pfp4.
python -B randomiser-spikes/p1_content.py --title .local/state/user/0000000000000000/4D530910 --pfp "$dataRoot" --groups 2 5 10 19
```

| Local inputs | Models found | Reward rows | Rows with models | If capped |
|---|---:|---:|---:|---:|
| Stock Disc 1 | 313 | 203 | 183 | 183 |
| Stock with Disc 2 | 501 | 203 | 203 | 203 |
| Vanilla cache with installed PFP4 content | 677 | 233 | 233 | 223 |

The model counts include the placeholder. The last column assumes filtering by
main model first, then taking up to `MaxGiftCars` per database group including
group 0. The script orders tied sort keys by row ID only to make the report stable.
The full comparison and missing-input skips were exercised on this checkout.

## Initial observations

- The stock database and both Vanilla AI variants share identical reward, starter
  and level definition rows. All 503 stock entries say purchased and installed, even
  with only Disc 1 present. Two are marked undrivable in stock and drivable in Vanilla.
- Matching the main model file inside each archive finds 313 stock models on Disc 1
  and 188 more on Disc 2. A loose Disc 1 folder for ID 1409 contains only metadata.
  Checking folder names alone misses that dependency. Two models have files on both
  discs.
- In the local Vanilla cache, 15 patches contain 176 distinct additional car IDs.
  Six patches also add 30 reward rows. A simple union with the 203 base rewards
  has 233 distinct row IDs and 233 distinct reward car IDs. Every additional award
  refers to a car in the same patch.
- Groups 10, 15, 19, 38, 41 and 50 exceed `PlayerLevelDef.MaxGiftCars` under this
  union. Group 19 has eight rows, a limit field of five and two rows sharing sort
  order 900. See the projected live results below for the observed order.

## Package and entitlement checks

In stock and Vanilla, joining `ContentOffersMapping.ContentId` to `Data_Car.Id`
where `ContentType = 1` identifies exactly the 188 Disc 2-only models. Packages
1, 2 and 3 map to 63, 69 and 56 models respectively. Package 4 has only type 2
mappings. Matching model files against the extracted Disc 1 archives and the
checkout's Disc 2 package ZIPs confirms the result. Twenty stock reward rows refer
to Disc 2-only models, split 14, 3 and 3 by pack.

- All four checkout packages and all 20 installed PFP4 packages have matching FM4
  marketplace headers and full licence fields. No unfinished install markers were
  present. This checks the inputs used by `src/disc2_install.cpp` and
  `src/dlc_licenses.cpp`. Only a live claim can demonstrate awardability.
- All 176 Vanilla patch models have a matching main model under the corresponding
  installed package. Type 1 mappings can list the same car multiple times. Of the
  176 models, 124 have multiple such mappings. Count distinct car IDs.
- The active PFP4 installation is in Normal mode. Its base and installed patch
  databases have **zero** driver reward rows. For a Vanilla test, stage **both**
  cached base and cached patch databases into private copies, following
  `Pfp4Modes.Switch`. Never switch the player's installation for this test.
- The launcher already distinguishes the placeholder and two Autovista-only models
  in [UnicornCars.cs](../launcher/Fm4StaticRecomp.Launcher.Core/Content/UnicornCars.cs).
  ID 1215 passes both drivable and file checks but is
  the placeholder. IDs 1346 and 1372 lack main models despite Vanilla setting their
  drivable flags. Exclude all three. The 17 genuine stock unicorns are a separate
  open question. No stock reward refers to them and the flag controls the Autoshow.

## Private Vanilla fixture

Staged at `.local/randomiser/content/vanilla` using the ignored `stage.py` in
its parent. The preflight found 201.28 GiB free and a 16.20 GiB copy. All 53
selected inputs matched the checkout's PFP4 1.3 manifest before copying. These
are the Vanilla database, 15 patch databases, standard AI tunables and 36 files
from the mod's Ka Skip Intro template. No player profile is used.

The isolated `state/user` tree has separate directories for shared content and
the Ka save. The 328-byte save header matches the checkout's
`ContentHeader.Build` output byte for byte. All 20 copied marketplace headers
passed and each Disc 2 mapping matched the copied archive files.

All 16,300 staged files matched their SHA-256 checks and had single links. No
reparse points were found. The 17 installed files substituted in the fixture and
all 53 cache inputs retained their original hashes. SQLite quick checks passed
for the base and installed merge databases, with 203 base and 30 additional rewards.

Use `-GameRoot .local/randomiser/content/vanilla/game` and
`-StateRoot .local/randomiser/content/vanilla/state` from the checkout.
`fixture.sha256` records the pristine state before gameplay. To make a separate
copy, run `python -B .local/randomiser/content/stage.py vanilla-next` with
Python 3.11+ on this machine. The script refuses to overwrite an existing fixture.

## Reversible Vanilla diagnostic

The ignored `.local/randomiser/content/diagnose.py` takes its starting database
and Ka XUID from a private copy checked against `fixture.sha256`. The offline
self-test exercised four variants, including groups 10 and 19, F40 on and off,
Ka reset, preserved saves, fresh cache and byte-for-byte rollback of the tested
components. It did not change the Vanilla fixture. No game runs were needed.

Only the live coordinator should use `apply` or `rollback`, with FM4 closed.
The helper blocks these operations if it detects the game. From the checkout,
use the following commands individually as appropriate.

```powershell
$diagnostic = '.local/randomiser/content/diagnose.py'
python -B $diagnostic status
python -B $diagnostic apply --xp 10 --f40 --fresh
# Save the printed token. After the test and game exit, substitute it below.
python -B $diagnostic rollback TOKEN
```

Each apply starts from the original Vanilla database, archives the previous
database and cache, and starts a fresh cache. `--fresh` also archives the save
XUID and restores the cached Ka. Without this flag the save stays in place,
including during rollback. Logs, captures, update data and DLC stay in place.
Use `apply --fresh` for the unmodified Vanilla database and a clean Ka save.

The diagnostic changes only XP to five times each group number through the
selected group, plus the optional single P0 F40 substitution. Group 10 reaches
50 XP, while group 11 remains at 95,000. Use `--xp 19` for the tie test after
confirming the game actually queues all awards. Any pre-existing XP in the Ka
template could affect the trigger. Check the first level shown and count offers.

## Live probes

Reviewed the local stock `fork.ps1` and Vanilla `vanilla.ps1` helpers. The
post-starter Ka snapshot contains only the save XUID. The stock Disc 2 source
resolves to the checkout's four-pack content directory. Neither tree had
reparse points. For a matched stock comparison, start from that same Ka snapshot
and the P0 variant with `-FastXp` twice. Add `-Disc2` only on the second run.
Use different archive names. This leaves group 1's cap unchanged, sets XP for
groups 1 and 2 to 5 and 10, and leaves the original thresholds from group 3.

Use the shared isolated gameplay setup, one run at a time. Record all choices
and the initially centred car. P2's starter screen placed choices alternately
around the centre, so left-to-right positions alone may not reveal sort order.
Fork from a save made
before the offer exists. Keep independent caches and content copies so an already
pending offer cannot mask the result. Group numbers refer to `DriverLevel` in SQLite.

| Group | Comparison | What to record |
|---|---|---|
| 2 | P0 Disc 1 run versus a replay with Disc 2 | Whether IDs 300 and 353 from pack 1 join the three Disc 1 choices. Claim one and reload. |
| 5 | Vanilla with and without the package containing patch 23000 | Whether three DLC cars join the two base choices. Verify a DLC claim. |
| 10 | Vanilla with patches 23000 and 28000 | Six candidates. Sorting before taking five would show 1424 second and drop 1349. |
| 19 | Repeat with patch 23552000 | Eight candidates. Check which five survive, if capped, and the relative order of 1399 and 1216 at sort key 900. |

For a faster isolated cap test after P0, change only group 1's `MaxGiftCars` from
seven to five on another private copy. Under ascending sort order the final two
choices disappear. This tests the cap independently of DLC merging.

## Live stock Disc 1 · accelerated

The second reward showed three cars on Ready To Tune, a centred MX-5 Miata with the MR2 and 240SX either side. No Civic or Golf was visible. The initial screen capture is manualKa/shots/claimScreen.png under the ignored live directory. It matches the offline expectation of three Disc 1 models. The five-car comparison can use secondPicker if it reopens with the same offer.

## Cap confirmed · Disc 1

Two new launches used the same firstPicker snapshot on the same diagnostic database except for PlayerLevelDef.MaxGiftCars at ID 1. At seven, the complete original test row appeared. At five the ends were Fiesta and Fit Sport, with SX4, F40 and Mazda 2 between them. Both ends were checked (pendingFive/shots/capLeft.png and capRight.png). The Scion xD and Yaris disappeared. This is consistent with taking the first five by ascending sort key and placing them alternately around the centre. This unique-key case alone cannot resolve ties.

## Disc 2 added to a pending offer

A copy of secondPicker with the same diagnostic database and all four checkout Disc 2 packages produced five choices from left to right — Golf GTi 16v Mk2, MR2 SC, MX-5 Miata, 240SX SE, Civic 1.5 VTi. On Disc 1 alone it had only the inner three. The two extra cars are IDs 353 and 300, exactly the predicted pack 1 additions. The Civic was selected and confirmed. The snapshot civic contains 14 files.

Installing content can change an **already displayed** offer, even though no new race was run. A history-aware implementation must prevent this while still allowing the next new offer to use the expanded pool.

After closing and reopening the Disc 2 run, My Cars showed the 1994 Honda Civic 1.5 VTi (E 275) beside the Ka and F40. See disc2Civic/shots/civicVerify.png.

## Live Vanilla · DLC and ordering

See [P1-remap](P1-remap.md) for all five-car lists. These tests moved group membership onto the pending Level 2 screen in private copies. In group 10, the game included patch 28000 at sort key 1500 and dropped the last row from 23000. In group 19, two launches put the Focus ST ahead of the RS3 at a shared key. In group 5, temporarily removing the copied package containing patch 23000 reduced five choices to two. Reintroducing that package brought back the three DLC models. These observations support filtering and sorting the merged candidates before capping. They do not establish a portable tie-break. Use distinct sort keys when generating offers.

A private base-only edit cannot assume it owns the final list when additional patch rows can sort ahead of base rows. The final priority test in P1-remap used five low keys. All five appeared, and a DLC model supplied by the base list persisted after restart. A complete solution still needs to know the true pre-edit width and preserve seen offers.
