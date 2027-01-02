# P2 · Starter selection

**PASS on stock 1.0. The first-car screen followed IECars. The independent level-zero reward edit left the screen unchanged.** Compare an unmodified starter list against two independent variants. Change only `Rewards_DriverLevelv3` at level 0 in one variant, then only `IECars` in the other. Check which change reaches the screen, garage and first race.

Use fresh private state for each variant. Keep the original extraction and release install intact.

## Baseline and controls

The F40 test leaves both starter tables unchanged, providing the starter baseline. The original level 0 list has seven entries and includes the Hyundai ix20 (1371). The eight-entry `IECars` list lacks the Hyundai and includes the Nissan Micra (1359). Both lists start with the Ford Ka (1358).

Replace the Ka with the Micra in the level 0 experiment and replace the Ka with the Hyundai in the independent `IECars` experiment. These substitutions avoid duplicate rows within either table.

## Live control · stock 1.0, Disc 1 only

After finishing the opening Alpine race, the first-car carousel showed **Agila, Fox, Aygo, Ka, C1, Micra, Spark** from left to right, with the Ka selected. I navigated to both ends. The order matches the first seven `IECars` rows placed alternately around the centre. The eighth row (107) has a Disc 1 model but was absent. The level-zero reward table omits two visible models (Micra and Fox). That table alone cannot explain the starter screen. This result does not distinguish a hard-coded seven from the configured limit.

Private captures include `afterfinish`, `starter1` through `starter3`, and `starterleft` through `starterleft2`. The save at the picker had the same six main files as before the intro. A separate achievement had been written. All six files matched byte for byte. The Ka was confirmed, saved, and entered the Ladera City Car Open. See the independent runs below.

## Independent runs after compaction

The first repeat uses an empty state and only the IECars substitution. The second uses an empty state and only the driver reward substitution. Each variant starts from the untouched extraction and runs the normal introduction.

### Candidate eligibility filter

Stock has exactly nine Data_Car rows with the Ka's ClassID 0 and FamilyBodyID 2. They are the eight original IECars plus the ix20. All nine have CarTypeID 1. The offline Vanilla base has the same nine and installed patch 32000 adds one more match, ID 1448 (smart fortwo). Treat these as candidates for event validation. A database class/body match by itself does not prove that an event accepts the car.

### IECars variant · only 1358 → 1371

After the standard Bernese Alps intro, the 2011 Hyundai ix20 took the Ka's centre slot. I navigated the carousel and confirmed Agila, Fox, Aygo, ix20, C1, Micra, Spark from left to right. The eighth row (107) stayed absent. After colour selection and confirmation the ix20 was the active car in career. Saved the seven-file XUID as ix20 before restarting. Private captures hyundai, ieCenter and ieAfter show the transition.

On a clean restart from the saved ix20 XUID the Hyundai was the active car. World Tour offered City Car Open at Ladera. The second event tile changed from the Ford Ka event in the Ka control to a powertrain event. The ix20 entered the three-lap opener, reached 30 mph in second gear, and the pause list identified the player's ix20 at F 200. This proves entry and playability, not a completed race. See ix20Intro/shots for the picker and ix20Ladera/shots/ixCity, ixEntry, ixLive and ixRace for the race.

### Level-zero variant · only 1358 → 1359

After a second normal intro with no other row changes, the Ka was still centred. Navigating both ends again showed Agila, Fox, Aygo, Ka, C1, Micra, Spark. The Micra did not move into the centre. See rewardPicker and rewardFull in live/levelZero/shots. In both runs the private scripts changed exactly one row, and SQLite integrity checks passed.

**Decision** — Use IECars for fresh starts in this build. Keep the category separate from driver-level rewards. The evidence does not rule out other uses of the level-zero rows. Test the remaining candidates, the maximum count for starter screens and other executable versions before relying on a general eligibility rule.
