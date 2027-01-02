# FM4 Randomiser — Implementation Plan

- [Upstream proposal in issue #218](https://github.com/i2kiselev/fm4-static-recomp/issues/218)
- [Development fork](https://github.com/AaronLeoCooper/fm4-static-recomp)
- **Status** — Proposal only. Review the issue and any maintainer feedback before starting a proof of concept. Neither technical approach has been verified against the game files.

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

Store the seed, algorithm version and displayed offers in the profile's `user/randomiser.toml`.
Save changes atomically when an offer first appears. Reopening a selection screen must reproduce
its choices. Refresh the catalogue for unseen offers when content changes. If an outstanding
offer requires missing content, explain how to restore it before claiming the reward.

Preserve this history across backups, profile imports, saves-folder moves, renames and temporary
switches back to Standard. Report damaged or incompatible state before generating new rewards.

## 5. Technical approaches to investigate

The actual reward schema and selection functions require inspection on a locally extracted
copy of FM4. Both approaches remain open.

### Approach A — Generate a seeded copy of the game database

PFP4 already switches career modes using different copies of `Media/db/gamedb.slt`.

1. Identify the tables defining starter and driver-level prize choices.
2. Read the available car catalogue, including installed DLC databases.
3. Generate the seeded schedule and update an isolated copy of the database.
4. Load that copy for the selected profile through a session-specific filesystem overlay.
   Preserve the shared game database and the original PFP4 mode caches.

**Advantages** — This may let the game handle selection, presentation and awarding through its
existing logic, with fewer changes to the recompiled game.

**Questions to test** — Do DLC merges override the choices? Can the launcher reliably identify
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

**Questions to test** — Do display and garage award paths use the same list? Are separate hooks
needed? How much work will it take to maintain the mappings for each supported executable?

**Starting points** — Review the Quick Race lap override in `src/game_hooks.cpp` and
`src/quick_race_laps.cpp`. See `config/rexglue/analysis/main-xex.toml` for hook definitions,
`config/rexglue/releases/rev1.toml` for Rev 1 mappings and `tools/port_release.py` for porting.

### Investigation order

Check Approach A first. If the database does not fully determine the choices, investigate
Approach B. Consider a hybrid if the database can allocate prizes and a small hook can record
which offers players have seen. Choose the simplest approach that meets the gameplay and save
compatibility requirements.

## 6. Proof of concept

1. Inspect the local reward schema and trace the first driver-level prize selection.
2. Substitute one known, valid car. Confirm the choice screen displays it correctly.
3. Select it, verify the garage receives it, then save and restart to confirm it persists.
4. Repeat for starter selection and verify the opening event is playable.
5. Compare stock FM4 and PFP4 Vanilla on the supported executable images.

Establish this behaviour before building the full randomiser and launcher controls.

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

Suggested first prompt from the local fork checkout:

> Read RANDOMISER_PLAN.md, CONTRIBUTING.md and upstream issue #218, including any maintainer
> responses. Investigate the locally extracted game database and determine how starter cars
> and driver-level prize rewards are defined. Evaluate both approaches before making code
> changes. Report the findings and recommend a minimal proof of concept.
