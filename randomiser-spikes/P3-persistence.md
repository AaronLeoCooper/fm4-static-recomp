# P3 · Offer presentation and persistence

**Launcher, offline trace and live replay complete.** Pending choices changed when the database or installed content changed. The [P5 follow-up](P5-hooks.md) identified a ready list and an acceptance signal. The save completion boundary remains open.

## A backup can contain the history and still lose it on import

I compared two copies of a synthetic marker on Windows with the checkout's Release build of Launcher.Core. One was at the planned `user/randomiser.toml`, the second in `user/<XUID>/randomiser.toml`. Each test also checked the synthetic save bytes.

| Operation | User root | XUID folder |
|---|---|---|
| Rename the profile | Kept | Kept |
| Create and extract a launcher backup | Kept | Kept |
| Import a stamped profile | Kept | Kept |
| Pass the extracted backup folder directly to the core importer | Kept | Kept |
| Import one XUID folder | Omitted | Kept |
| Import the sole candidate returned for the extracted backup | Omitted | Kept |
| Copy saves into a folder with a conflicting profile ID | Kept | Kept |

The test calls the launcher core and mirrors the picker's single-save decision. It does not drive the UI. The move test checks the copy and renamed backup before source removal.

- `Updates/SaveBackup.cs` includes loose user files and skips the shared content link. It omits the parent profile stamp.
- `MainWindow.Profiles.cs` passes stamped profiles through intact. For an unstamped backup, the picker resolves a single candidate to its XUID directory. Setup uses the same picker.
- `Profiles/ProfileStore.cs` copies the directory it receives. It never sees a marker above that directory. A backup ZIP alone is insufficient evidence that restore works.

Either keep the planned location and explicitly associate history with the selected save during import, or test a per-XUID file in the runtime before changing the plan. Never copy a sibling career's history by guessing. The launcher test does not establish whether the game tolerates extra files or whether cloud sync preserves them.

### Reproduce from the checkout

```powershell
dotnet build launcher/Fm4StaticRecomp.Launcher.Core -c Release
pwsh -NoProfile -File randomiser-spikes/p3_profile_probe.ps1
```

Each run uses a unique directory in `.local/randomiser/persistence`, including its own content link and synthetic save. No installed profile is required.

## Native trace points for the 1.0 build

The stock profile schema has level and last-rewarded-level counters. Neither a level counter nor a garage row identifies every option the player declined. I found no obvious pending list in the profile schema or new-profile tables. That leaves open the possibility that the game stores it elsewhere.

- The existing XP screen hooks bracket the post-race bars. They can help time a capture. They do not identify the prize list.
- `Fm4WorldTourSceneEvent` at 0x826351D4 receives the screen in r3 and an event hash in r4. At the trophy event the fast-forward code checks the range at screen offsets 0x2B0 and 0x2B4. The same event handler has a mapping in Rev 1. In the local 1.0 translation the event path calls 0x82634C40 with a separate range at +0x2C0, then passes the earlier range to 0x82423DA8. Do not infer car IDs from either range without a live comparison.
- The fast-forward logic also observes a popup pointer at +0xB4. It covers messages and other awards. Logging a draw on every popup or every nonempty queue would incorrectly consume cars.

Monitor a known list from P0 during first display, selection and the next save. Compare with a non-car popup and the independent P2 starter screen. The decisive observation is the final ordered IDs plus reward identifier at presentation. A level-up notification alone is insufficient.

### Follow-up trace · 1.0

The translation narrows the World Tour lead. At 0x826352E4 the trophy event passes **the entire** +0x2B0 range to 0x82423DA8. That helper shifts survivors by a 32-byte stride, destroys the tail and updates the end. Here the argument already reaches the end, so this is a clear operation. Separately, 0x82634C40 forwards +0x2C0 to 0x826347F8 and 0x82628758. The latter iterates 32-byte source objects and 24-byte destinations at +0x274. The loop count comes from that destination range. Neither range is evidence of a flat array of model IDs. Keep this event out of draw accounting.

The local UI archive lists distinct scenes numbered 245 (gift car), 909 (XP) and 910 (post-race level rewards). These are leads for correlating the actual on-screen transition. The archive names alone do not tie them to a code address or establish that all three appear in this career path.

### Existing observation sites

| Site | 1.0 | Rev 1 | What it can establish |
|---|---|---|---|
| `Fm4CarPickerScene` | 0x8297F948 | 0x8298AB00 | Front-end scene stack as it changes |
| `Fm4GraphicsOptionText` at `kStringLookup` | 0x823A4780 | 0x823A4410 | String table and lookup key when text is requested |
| `Fm4XpBarsDone` | 0x82537E8C | 0x8253D1D4 | A timing reference for the post-race route |
| `Fm4WorldTourSceneEvent` | 0x826351D4 | 0x8263AEB4 | Globe events, including trophy presentation |
| `kMakeScreenCallback` | 0x824EDDE8 | 0x824F1DD0 | Creation of one kind of screen action callback |
| `kShowYesNo` | 0x824EF660 | 0x824F3588 | A generic confirmation dialog |

The first four are existing hooks. The last two are guest helpers called by host code. Addresses come from `config/rexglue/analysis/main-xex.toml`, `guest-addresses.toml` and `releases/rev1.toml`. Only 1.0 has a local generated translation. Rev 1 entries are checked-in mappings, with no live verification here.

In the 1.0 scene visitor, r3 + 0x20 points to a list sentinel. Node +8 yields the scene. A nonzero byte at scene +0x4D skips removal candidates. The visitor calls 0x8297D528, which can dispatch the scene update via vtable +8. The host already checks the initialization flag at +0x4C. Its `PublishPickerRows` extracts render handles, so counting those controls cannot establish the number of actual offers.

In the stock Disc 1 database, the 503 `Data_Car` rows yield 1,006 different low 16-bit values after parsing the numeric suffixes of `DisplayName` and `ModelShort`. This supplies a model-specific test for the lookup hook. Verify that r4 actually receives these values and check the source table in r3. Collisions with unrelated UI text, other releases and DLC are still possible. A localized label can be resolved early, repeatedly, or only on focus.

### Which list to inspect first

The generated 1.0 code exposes a shared list-query path. Quick Race provides a positive control because the checkout already identifies the query at 0x825E7BB0. Its destination is the buffer at r1 + 0x90. The same buffer goes to 0x82665FC0 in r4 at 0x825E7C9C. There the game copies the string to an object field at +0x7C, stores r5 at +0x98 and sets a flag at +0x78. Treat this as submission, before the result is available. There are 31 direct calls to this function in this translation.

One other caller worth testing is 0x82508B20. At 0x82508D0C it submits a buffer at r1 + 0x120 with the list object taken from r31 + 0x2B8. The initializer at 0x8250B6B0 stores a list object at the same offset before calling that function conditionally. The car selector subclass constructed at 0x8250D500 also initializes this field. Whether this route submits a prize query remains unconfirmed.

For a scene trace, the 1.0 base car selector constructor at 0x8250D268 installs vtable 0x82034114. Six direct subclass constructors call this function before installing their own vtables. Three have existing names in the checkout (My Cars, Register Car and lobby). The other three lead to 0x8203428C, 0x8203441C and 0x820397B4. Check all scene transitions including other classes. A filter on the base vtable would miss these subclasses.

### Claim boundary

At 0x824EDDE8 the game copies the two words from the pair in r4 into callback object offsets +8 and +12. The checkout identifies this pair as screen and action ID. At 0x824EF660 the confirmation helper forwards the two callbacks into dialog creation, then sends action 155 through 0x82518C30 to the owner's virtual function at +0x64. These calls **construct** a dialog. They precede the player's answer. Only one direct call to 0x824EF660 appears in the generated 1.0 code. Generic dialog use cannot be assumed for a prize. Trace the actual selected action and subsequent garage save before naming a grant function.

### Smallest testable probe

1. Use `--fm4_log_strings=true` on the private checkout to time screenshots against the stock UI. This exists in `src/string_log.cpp` and `tools/render_tests/routes.py`. The logger suppresses repeats and reports lookups, so never use it to count offers.
2. Start with **one read-only diagnostic in the existing `Fm4CarPickerScene` hook**, before its flow-based early return. Log only changes in flow, top two non-removing scene vtables, initialization flags and popup presence. Correlate a P0 offer, cursor movement, cancel if available, confirmation, the first thumbnail and the saved garage. Repeat for P2 and a non-car popup. Keep first display separate from subsequent focus changes.
3. If the scene trace isolates the screen, add a temporary **1.0-only** observation at 0x82665FC0. Classify a bounded, validated r4 string against the reward table and column names, recording only the matching category and caller return address. Check the track query control first. If a reward query matches, follow its specific caller to the populated data source and compare its ordered IDs to the screen. Zero matches leave open preloaded rewards or another database path. Use the existing string lookup hook's r3, r4 and caller as a separate way to find where candidate names are bound.
4. Accept a persistence trigger only when it gives the correct reward identifier and final ordered options exactly once per first display, including a multi-level race. Require a different signal for the selected ID and an independent reload confirming the award. The proposed query site has no checked-in Rev 1 mapping. Port and verify it separately if needed.

I inspected the local generated functions read-only and cross-checked the existing Rev 1 mappings in source. No native hook was added or tested in this investigation.

## Recovery experiment

1. Preserve a closed, isolated state before the reward. In one copy show the offer, let any save finish, then exit without claiming. Record the choices and any changed save files.
2. Reopen a clone unchanged as a control. In a second clone, change one eligible candidate in the private database before launching. Observe whether the pending choices survive, regenerate or the career rolls back. Never swap the database during a run.
3. Check the claimed car after restart and compare the next reward. A pending offer and a confirmed claim need separate evidence. If the game rolls back before the screen, retry from the recorded offer without advancing the pool twice.

P4 also found that virtual reservations can differ even when displayed history matches. Persist the current cycle's used IDs or equivalent replay data alongside ordered offers, algorithm version and original seed. Test content removal before claim. No runtime hook has been implemented.

## Live save boundary · first-car control

The private XUID snapshots taken before the intro and at the starter picker have identical content hashes across all six files. Outside that directory an achievement file appeared on finishing the race. After confirming the Ka, the game wrote the profile and player database and added the first thumbnail. The existing save files compared here do not establish which starter list was displayed. The seven-file Ka snapshot is a useful control for the first level-up.

## Live save boundary · driver reward

On the private accelerated Disc 1 build, the Level 1 notification was followed by the F40 at the centre of the Sport Supermini picker. The preManualResult XUID snapshot differs from firstPicker in ForzaProfile, PlayerDatabase and two ghost files. Three copies around the first display (manualWrite, firstReward and firstPicker) matched across all 12 files. The first F40 name lookup followed the Level 1 notification by seconds. Logging just the selected name would omit the other cars. The private firstPicker snapshot predates the claim and is safe for cloned comparisons.

The log looked up Ready To Tune **before** the first F40 name, a minute before the actual second selection. A category lookup would have incorrectly marked level 2 as already seen. The race queued both rewards. After the user confirmed the F40, the secondPicker snapshot had a new thumbnail, a changed profile and changed player database. The centred Miata was visible then.

## Pending-offer A/B result · stock 1.0

| Source | Private database on next boot | Result after Play Career |
|---|---|---|
| secondPicker after claiming F40 | Byte-identical diagnostic | Level 2 Ready To Tune reopened directly with three cars. F40 was present in My Cars after the second claim. |
| firstPicker before claim | Same F40 diagnostic | Level 1 Sport Supermini reopened directly with the F40 centred. |
| Same firstPicker | Only group 1's F40 row reverted to Punto | The 2010 Fiat Punto Evo SPORT was centred instead. |

The two Level 1 cases use separate caches and copies of the identical XUID. Private captures are pendingSame/shots/reopened.png and pendingFiat/shots/reopened.png. A pending level survives, but the game reads the current candidates again. The two copies have the same completed race. Neither requires driving again.

A schedule regenerated from the current pool on each launch can retroactively change a seen reward. Preserve the ordered list from the first display and reapply it on resume. Keep a claim separate from first display and use the already-seen entry on replay. A static schedule alone still needs an observation mechanism or an equally reliable way to distinguish seen from unseen offers.

The secondPicker A/B in P1 confirmed three choices without Disc 2 and five with it on a previously seen reward. The current availability filter affects replay just like the base reward substitution does. Do not extend the pending list or consume a second draw because the current cap or availability changed. If required content is lost, the game may silently filter it out. The launcher needs to check for missing models before the game shows the pending offer.

## Loose XUID marker · inconclusive

After claiming the ix20, I placed a comment-only randomiser.toml beside the title directory in the private XUID before boot. Career loaded, displayed the correct Hyundai and retained the file. After waiting in the homespace and entering the Go Race submenu the scripted driver logged button transitions, but the UI stopped responding to A, B and Down. The 3D background kept animating. A new copy of the same seven-file save with no marker, fresh caches and earlier inputs reached the World Tour map. This is not a controlled attribution. Keep the planned root file with explicit picker support as the conservative option for now. No evidence that the marker caused the interruption.

## Restoring the original three choices with Disc 2 present

Replayed secondPicker again with the same four Disc 2 packages and the same diagnostic database as the five-choice run. This time only MaxGiftCars for level 2 was reduced to 3. The first three database IDs were already the original 1110, 1282 and 1395. The resulting carousel was MR2 SC, MX-5 Miata and 240SX SE, matching Disc 1 exactly. The database cap is therefore one usable control for freezing the width. It only sufficed here because new rows sorted after all three original models. In general, restore both ordered IDs and width. See live/pinnedThree/shots/pinThree.png and its local runtime log.
