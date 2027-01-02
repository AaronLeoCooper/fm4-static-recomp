# FM4 Randomiser — Implementation Plan

- [Upstream proposal in issue #218](https://github.com/i2kiselev/fm4-static-recomp/issues/218)
- [Development fork](https://github.com/AaronLeoCooper/fm4-static-recomp)
- **Status** — The [opt-in prototype](guide/randomiser.md) connects the launcher and game.
  [Spike results](randomiser-spikes/RESUME.md) and [prototype checks](randomiser-spikes/prototype.md)
  cover stock 1.0, stock Rev 1 USA and PFP4 Vanilla.

## 1. Objective

Introduce an optional seeded Randomiser career mode inspired by the Gran Turismo 4 Randomizer mod.
Support stock FM4 and Project Forza Plus 4 (PFP4) Vanilla. Keep the existing career structure
and prize car selection screens while randomising the cars on offer. Players can share a seed
to compare runs with the same game version and installed content.

## 2. Agreed gameplay behaviour

| Feature | Behaviour |
|---|---|
| Seed | Use the profile name when that profile first enters Randomiser. |
| Profile rename | Preserve the original seed. |
| Starter cars | Randomise the choices among cars eligible for the opening event. |
| Level-up prizes | Randomise every option and keep the original number of choices. |
| Car pool | Include all installed, drivable cars across every performance class, including Disc 2 and DLC. |
| Additional DLC | Include newly installed cars in future draws. |
| Duplicates | Avoid repeating offered models until the pool is exhausted. Keep each screen unique. |
| Existing careers | Keep earned rewards, garage, credits and progress. Apply changes to future offers. |
| Skip Intro saves | Keep the existing starter car. |
| Harder AI | Support both settings alongside PFP4 Vanilla. |
| Other progression | Preserve Vanilla earnings, events, prices and unlocks. |

## 3. Launcher integration

Follow the launcher's existing install-wide career mode behaviour. The active PFP4 mode lives
in `setup-state.json`. Each profile records its last accepted mode in `profile.toml` so the
launcher can warn on Play when the selected rules have changed.

- Offer Standard and Randomiser in setup and Settings. Default to Standard.
- On PFP4, require Vanilla before enabling Randomiser. Explain how to switch in Settings.
- Persist the selected game type for the install. Changing profiles leaves it unchanged.
- Record each profile's last accepted setting. Warn before an existing career enters or leaves
  Randomiser. Cancelling leaves that profile unchanged.
- Keep each profile's seed independent and display it in profile management.
- Apply the same checks when launching through a frontend. Block incompatible builds with a
  clear message so a Randomiser career cannot accidentally run with Standard rewards.

## 4. Deterministic rewards and persistence

Use the trimmed, case-sensitive original profile name encoded as UTF-8. Version the algorithm.
Rank candidates using a stable hash such as XXH3, available through the SDK, with the seed,
reward identifier and stable car ID as inputs. Break ties by car ID. Exclude placeholders,
Autovista-only models and cars that cannot be awarded or driven.

Process rewards in career order. Remove offered models from subsequent draws until the eligible
pool is exhausted. When refilling the pool, exclude models already on the current screen.

### Mid-career activation

A player who enables Randomiser at level 20 should get the same level 21 choices as a fresh
Randomiser career with the same seed, game version and unchanged car pool. Compute the earlier
draws to reserve those models without granting retrospective prizes or changing the garage.

### Save and reload

The proposed `user/randomiser.toml` location needs explicit handling when importing a selected save.
Store the seed, algorithm version, reward position, ordered offers, claim status and current
cycle reservations with the career. Include models reserved during mid-career activation.
Save changes atomically when an offer first appears. Reopening a selection screen must reproduce
its choices. Refresh the catalogue for unseen offers when content changes. If an outstanding
offer requires missing content, explain how to restore it before claiming the reward.

Preserve this history across backups, profile imports, saves-folder moves, renames and temporary
switches back to Standard. Report damaged or incompatible state before generating new rewards.

## 5. Technical approaches

The original options below explain the trade-offs. The [recommendation](#recommendation-after-the-spikes)
uses Approach A for allocation and the observation part of Approach B for persistence.

### Approach A — Generate a seeded copy of the game database

PFP4 already switches career modes using different copies of `Media/db/gamedb.slt`.

1. Identify the tables defining starter and driver-level prize choices.
2. Read the available car catalogue, including installed DLC databases.
3. Generate the seeded schedule and update an isolated copy of the database.
4. Load that copy for the selected profile through a session-specific filesystem overlay.
   Preserve the shared game database and the original PFP4 mode caches.

**Advantages** — This may let the game handle selection, presentation and awarding through its
existing logic, with fewer changes to the recompiled game.

**Open questions** — Can the launcher reliably identify
available models and preserve offers already shown? Can the game load the isolated copy on all
supported platforms? The launcher's existing SQLite reader has limited editing capabilities.

**Starting points** — See `Pfp4Modes.cs` and `Pfp4Installer.cs` for database switching and caching,
`UnicornCars.cs` and `SqliteFile.cs` for existing database access, and the ShiftGlue SDK's
`HostPathDevice` and `VirtualFileSystem` for possible overlay support.

### Approach B — Hook prize selection at runtime

1. Locate the functions that build and display starter and driver-level reward lists.
2. Read the available catalogue after the game loads installed content.
3. Replace candidate IDs before presentation. Verify the game grants the selected replacement.
4. Map the hooks for the 1.0 and Rev 1 executable images. PFP4 uses the 1.0 code image.
5. Pass `--fm4_randomiser=true` from the launcher for Randomiser sessions only.

**Advantages** — Shared databases stay untouched. Runtime hooks may provide direct access to
the merged car catalogue and the moment each choice is displayed or claimed.

**Open questions** — Can the observer distinguish every starter and prize flow? Where does
FM4 finish saving an award? How much work will it take to maintain the mappings for each image?

**Starting points** — Review the Quick Race lap override in `src/game_hooks.cpp` and
`src/quick_race_laps.cpp`. See `config/rexglue/analysis/main-xex.toml` for hook definitions,
`config/rexglue/releases/rev1.toml` for Rev 1 mappings and `tools/port_release.py` for porting.

### Recommendation after the spikes

**Prototype a hybrid on both tested stock code images.** Let FM4 present, award and save the cars.
Use a private session database to control the choices and a read-only runtime observer to
record what the player actually saw. Keep Standard unchanged and fail closed for unsupported
images or missing required content.

1. **Generate the session database.** Start from the selected mode and AI variant. Keep
   [starter selection](randomiser-spikes/P2-starters.md) in `IECars` separate from driver
   prizes. For each prize, determine the eligible width, check row IDs against all installed
   patches and sort the generated rows ahead of competing rows. Pin the cap to that width.
   [P7](randomiser-spikes/P7-live.md) verified five generated choices at actual level 10
   with the original DLC patches. Recheck ordering and eligibility for other content sets.
2. **Freeze the first ready offer.** [P5](randomiser-spikes/P5-hooks.md) identified the
   active reward query and read its complete ordered result before scrolling. Reserve those
   models once. A five-car limit returned three cars on Disc 1 and five with Disc 2.
   Reopening a pending save can change its list. Restore both the saved IDs and width,
   and apply catalogue changes to future draws only.
3. **Reconcile acceptance with the save.** The [claim trace](randomiser-spikes/P5-claim.md)
   distinguished acceptance from cancellation. Persist the selected ID separately until the
   game save confirms the outcome. Reopening or cancelling must never consume another draw.
   The [post-race check](randomiser-spikes/P5-race.md) found a second picker flow and
   recovered an unclaimed offer from a copy made immediately after acceptance. A duplicate
   already in the garage still needs a live test.
4. **Preserve career history.** [P3](randomiser-spikes/P3-persistence.md) found that selecting
   a save for import can omit a history file at the user root. Associate history explicitly
   with the selected career. [P9](randomiser-spikes/P9-recovery.md) tested this through
   Launcher.Core with an explicit backup root and selected XUID. [P4](randomiser-spikes/P4-draws.md) shows why skipped draws
   must be recorded and why a jump in level alone cannot prove that a prize was skipped.

The database can change a pending offer on reload. A runtime observer can detect that change
but cannot recover the original choices without saved history. This is the reason to combine
the two approaches. [Rev 1 USA](randomiser-spikes/P6-rev1.md) passed both pending lists,
cancel, claim and garage reload on a transferred save. Keep the image-specific guard and
repeat post-race checks there. PFP4 uses 1.0 code.

## 6. Proof of concept and next experiment

1. Inspect the local reward schema and trace the first driver-level prize selection.
2. Substitute one known, valid car. Confirm the choice screen displays it correctly.
3. Select it, verify the garage receives it, then save and restart to confirm it persists.
4. Repeat for starter selection and verify the opening event is playable.
5. Compare stock FM4 and PFP4 Vanilla on the supported executable images.

Steps 1–4 passed for the tested stock 1.0 cases. The ix20 entered the opening event.
The F40 survived a restart and could be driven. Step 5 covered PFP4 Vanilla on 1.0.
The late-level runs used accelerated progression. [P8](randomiser-spikes/P8-overlay.md)
verified a pending three-car offer across a restart and added content. Missing content
blocked the detached helper. Restoring it reproduced the generated database. The next
offer included a newly installed car and persisted after restart.

**Next, verify saved progress and garage counts independently.** Start with a model
already in the garage. Compare a pre-write snapshot, a completed grant and a conflicting
save. Require evidence of one more instance and the expected reward advance before
marking a claim complete. Then connect preflight and recovery to a private launch and
import test. The prototype now performs launcher checks. Automatic save confirmation remains open.

## 7. Testing and acceptance criteria

- Check fixed seed examples across Windows, Linux and macOS. Matching seeds, game versions
  and content histories should reproduce the same choices. Compare several different seeds.
- Test pool exhaustion, multi-level rewards, reloading a pending offer and installing DLC mid-run.
- Check Disc 1 alone, Disc 2, DLC and PFP4 Vanilla with Harder AI both on and off.
- Verify every offered starter can enter the opening event and every selected car reaches the garage.
- Compare mid-career activation with a fresh seeded run at the same level.
- Switch profiles and game types, rename a profile, import a save and restore a backup.
  Verify garage contents, progression, seeds and previously displayed offers survive.
- Verify Standard behaviour and confirm original databases and PFP4 caches remain intact.

Run the launcher suite with `dotnet test launcher/Fm4StaticRecomp.Launcher.sln`.
Configure with `-DFM4_BUILD_TESTS=ON`, then build and run `fm4_unit_tests` for native changes.
Use synthetic catalogues and schedules for automated tests. Tests requiring game files should
read locally supplied files and skip when they are absent.

## 8. Contribution requirements

Follow the [upstream contributing guidelines](https://github.com/i2kiselev/fm4-static-recomp/blob/main/CONTRIBUTING.md).
Review feedback on issue #218 before committing to an approach. Keep the feature off by default.
Discuss third-party dependencies before adding them. Never commit game databases, game assets,
executables or generated translations. Follow the existing source conventions and licensing
headers. Update the player guides and README features table when implemented. Target the next
release branch when one exists, otherwise main.

## 9. Resuming in Codex CLI

Read the [spike handoff](randomiser-spikes/RESUME.md), [contribution rules](CONTRIBUTING.md)
and any new feedback on [issue #218](https://github.com/i2kiselev/fm4-static-recomp/issues/218).
Start with the recovery experiment in section 6. Keep the game, profile, content and
cache copies isolated. Run only one game session at a time.
