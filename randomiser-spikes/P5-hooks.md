# P5 · Observe the stock 1.0 reward screen

**The stock 1.0 picker exposes the ordered model list.** The shared car selector can be identified as a reward picker by its active query. Its ready result contains the model IDs before the user scrolls. A separate popup carries the selected model after acceptance. Verify ownership against the next save.

This Windows diagnostic uses private copies of the stock `firstPicker` and `secondPicker` snapshots. Accelerated XP and the F40 substitution are test conditions carried over from P0. The later [Rev 1 replay](P6-rev1.md) and [post-race check](P5-race.md) extend these results. The diagnostic remains separate from production.

## Instrumentation

The Windows 1.0 Release build compiled and linked with an environment-gated, read-only observer. `Fm4CarPickerScene` reports scene and popup transitions before the existing flow filter. The diagnostic compares values near the active scenes to a private set of model IDs derived from the stock database. `Fm4GraphicsOptionText` also reports potential matching localization keys and the caller address. These are search hints. Validate offsets and timing independently before using any event to persist an offer.

The second incremental build also observes `Fm4ScreenAnswer` (0x824E48B8) and the existing thumbnail start and end hooks. The 1.0 answer handler copies r4 into fields +0x1C8 and +0x1BC before dispatch. This provides a control for the main menu exit dialog even if the car confirmation uses a different handler. The temporary installer reproduced the expected source bytes and refused an already instrumented or incompatible source.

## Reproduce the temporary build

Use the checkout with FM4 closed and a local extraction at `../extracted/fm4`. Each build is incremental here. The host source contains a NUL byte, so the helper preserves the exact original bytes and refuses to restore over unrelated edits.

```powershell
python -B randomiser-spikes/p5_probe.py install
python -B randomiser-spikes/p5_probe.py check
pwsh -NoProfile -File tools/build.ps1 -Parallel 6
$env:FM4_P5_MODELS = (Resolve-Path .local/randomiser/p5/models.txt).Path
# Launch only the private session. Close it before restoring the build.
$env:FM4_P5_MODELS = $null
python -B randomiser-spikes/p5_probe.py restore
pwsh -NoProfile -File tools/build.ps1 -Parallel 6
```

## First diagnostic boot

The original broad field search failed on the title screen. The trace reported the splash scene, then immediately logged an unhandled guest read violation at 0x40180150. Treat that run as invalid. A readable permission flag alone is insufficient evidence that an arbitrary word is a live object pointer. The revised diagnostic uses bounded copies from the current process and skips incomplete reads. The final probe follows the specific layouts below and omits the speculative scan.

## Live observation · stock 1.0, firstPicker

The retry used bounded local copies and skipped unreadable ranges. It completed both pending offers on one isolated save. Times are local to the 17:30 run on 2027-01-02. The first fault is archived privately as `p5Fault`.

| Event | Evidence |
|---|---|
| Open Level 1 | At 17:30:54.806 the active picker appeared in flow 10 with vtable 0x82034114. The first localized F40 lookup followed 5 ms later. |
| Move focus | All seven matching keys came from LR 0x82360E00. The sweep gave 1047, 1082, 1374, 340, 1261, 1037, 1061 from left to right. Only the focused name was observed at first. |
| Choose colour | In scene 0x82027614 the model at *(screen + 0x168) + 0x28 tracked 340, 1261 and 1282. The inline value at +0x204 was transient. |
| Cancel | Back from 0x8202804C dismissed the confirmation without a grant. Back from colour opened a new picker object for the same level. A second cancellation after previewing model 1261 returned focus to 340. |
| Accept | At 17:32:11.662 and 17:32:33.873 the colour screen opened popup 0x82045E7C. Its +0x160 field and *(popup + 0xC0) + 8 agreed on 340 and 1282 respectively. It immediately opened child 0x8202A88C. Neither approval nor cancellation triggered `Fm4ScreenAnswer`. |
| Save | Each accepted car rendered **two** thumbnails, then produced one new thumbnail file. The new files were written at 17:32:13 and 17:32:35. The picker for the second reward appeared at 17:32:15.244 and showed 1395, 1110, 1282 from left to right. |

### What this means for the hook

- 0x82034114 is the shared car selector. The scene update at 0x825DD6F8 branches to 0x825141E8. The same update is used for the confirmation popup. Scene identity alone is insufficient for an offer key. On cancellation even the same offer can get a new scene address.
- The model lookup at 0x82360E00 is the return from a generic text virtual call in 0x82360DD0. Cursor motion can supply every ID for offline verification. A player who claims the initial model need never trigger the other lookups.
- The colour update at 0x824FBC80 passes +0x204 to 0x824307B0 then clears the field at 0x824FBD2C. The first colour preview alone cannot prove a claim.
- 0x825DDC80 constructs the popup with vtable 0x82045E7C in a 384-byte object, initializing +0x160 to zero. The observed model in that field is a promising **grant-in-progress** signal. It precedes the actual save. Restrict this to an identified pending prize and reconcile with saved state after reload. Other purchases may share this route.
- No model IDs matched the first shallow search in the selector itself. The setup function 0x8250EAC8 constructs a provider at screen +0x174, passes it and the list at +0x16C into vtable slot +0xF8, saves the result at +0x178 and forwards that result through slot +0x90. These are the next locations to check for an ordered data source.

The two claims are preserved in the private `.local/randomiser/p5/claims.log`. Static follow-up supports the popup payload interpretation. At 0x825F2AD0 the game copies payload +8 and +12 through the pointer at screen +0xC0 into +0x160 and +0x164 before branching to 0x825EEF88. This matches the two observed fields. The exact caller still needs direct verification, as described in [P5 claim path](P5-claim.md).

## Non-car control

The 17:34 reboot reused the claimed save. At 17:34:09 the main menu exit dialog (vtable 0x82024B6C) appeared above the splash screen (0x8204649C). At 17:34:11 cancellation produced action 0x7E570002 on the splash screen via `Fm4ScreenAnswer`. This proves the observer ran on the control, while the prize dialogs in the same diagnostic did not trigger it. The exit and car confirmation popups also shared update address 0x825DD6F8 with the selector. Never treat this update address as a reward identifier.

The private garage reload after both claims showed **240SX SE E 275 and Ferrari F40 S 700**. See `live/p5Garage/shots/garage240.png` and `garageF40.png`. The My Cars scene used vtable 0x8203AA4C and looked up both model names at the same 0x82360E00 text routine used by the reward picker. A name hit also occurs outside reward selection.

## List binding · Level 1 replay

At 17:35:08.230 the 1.0 picker vtable resolved slot +0xF8 to 0x82508190, +0x90 to 0x8297A0E8 and +0x74 to 0x825361E0. The list at +0x16C, provider at +0x174 and data source at +0x178 had vtables 0x8204D1EC, 0x82054D74 and 0x82055A54 respectively. The F40 lookup's parent 0x824F88AC was also seen in My Cars. Generic matching values in unrelated UI structures, including 300 and 353, did not reconstruct this Level 1 list.

The generated 1.0 code shows how to narrow the search. The factory at 0x82508190 submits a query via 0x82665FC0 at 0x825086F0. Its 208-byte object is initialized at 0x82674CA8. The range at +0x20/+0x24 contains 48-byte records searched by key in 0x824F5C18. For key 0, the pointer at record +8 leads to a worker with a readiness byte at +8 and result pointer at +12. The helper at 0x82837C08 waits for this readiness byte. A read-only observer should skip unfinished results. Row objects built at 0x8265B8E8 hold a result pointer and index. The index needs resolving through the result object before it can identify a model.

## Ordered IDs · stock query result

The 17:37 replay identified the result object. At picker entry the reward query was visible, but the result had no rows. At the next diagnostic sample 254 ms later, a 56-byte range represented seven records. The first probe inspected only the first six and matched 340, 1261, 1374, 1037, 1082 and 1061 in database order. The interval reflects the sample rate. A hook must wait for a ready result on a subsequent update.

| Step | Verified 1.0 layout |
|---|---|
| Picker | Flow 10, base selector 0x82034114, pointer at +0x178 to source 0x82055A54 |
| Query | String at source +0x7C refers to the driver reward table, reward model column and sort order. Ordinary garage lookups alone do not qualify. |
| Ready result | Only the observed single key-0 entry with no alternate ordering. Worker +8 is nonzero. Worker +12 points to an object with vtable 0x820D273C. |
| Count | The method at vtable +0xA0, 0x8284CA80, divides the difference between fields +0x1C and +0x18 by eight. |
| Column zero | 0x8284E070 takes the first pointer in each eight-byte record and adds 48 times the column index. 0x8284D258 decodes type 2 as a big-endian 64-bit integer at +8. For the small positive model IDs tested here, the low word is at +0x0C. Type 1 has a different layout. |

The filtered probe begins at `Fm4CarPickerScene` (1.0 address 0x8297F948). It checks the active flag at +0x4C and skips scenes marked for removal at +0x4D. The expected count comes from the returned rows. A SQL limit can exceed the available models. The probe requires integer tag 2 and a zero high word, validates every ID against the test catalogue and rejects a partial read. Cache the complete order once for the pending level, including models the cursor never visits. When the same level and list reappear after cancellation, log re-entry without consuming another draw.

The popup path needs an additional check. A colour scene must own the grant popup through +0xB4, both model fields must agree and the model must belong to the currently pending offer. This detects acceptance before saving. The diagnostic tracks a single private career in process memory. It cannot provide cross-process persistence, validate a failed save or recover from changed content. The string matching, limited test catalogue and 1.0-only layouts still require validation on other versions and on fresh post-race offers.

## Filtered events · private replays

The observer uses the active, initialized picker and waits for a ready result. This is a signal that a list is ready to display. It does not prove which frame reached the monitor. The observer never moves the cursor. The controller script exercises the UI after the first observation. All IDs below follow the returned query order, starting with the centre, then alternating right and left.

| Trace under live/ | Level | SQL limit | Observed IDs | Accepted |
|---|---|---|---|---|
| p5Events | 1 | 7 | 340, 1261, 1374, 1037, 1082, 1061, 1047 | 340 F40 |
| p5Events | 2 | 5 | 1110, 1282, 1395 | 1395 MR2 SC |
| p5Disc2 | 2 | 5 | 1110, 1282, 1395, 300, 353 | 300 Civic 1.5 VTi |

At 17:39:03.644 the first complete level 1 offer appeared in the trace 5 ms after the query and 1 ms after the F40 name. The Mazda 2 colour preview was abandoned after cancelling its confirmation. Returning to the picker produced one reentry at 17:39:32.487. No extra offer or acceptance fired. Accepting the F40 at 17:39:41.172 preceded the level 2 offer at 17:39:44.766. Both levels produced a single accepting event each. The MR2 acceptance did not depend on visiting the rightmost option.

The independent Disc 2 run reopened secondPicker with the four copied packs. All five IDs were known before the first directional press. The complete focus sweep from centre to left to right was 1110, 1395, 353, 1395, 1110, 1282, 300. The accepting event identified the Civic and the game returned to Play Career. These traces test the distinction between an issued limit, an available row count and a choice. The earlier F40 and Nissan claims have the independent garage check.

The final diagnostic tightens query matching to the observed level predicate and limit. In p5Strict, lowering the first cap from seven to five produced exactly 340, 1261, 1374, 1037 and 1082. The SX4 colour preview was abandoned. Re-entry produced no second offer. Accepting 340 was followed by the three-row level 2 offer with its original cap of five. The same diagnostic produced the five-row p5Disc2 trace.

## Cleanup

Programmatically checked all 11 offer, re-entry and acceptance records across p5Events, p5Disc2 and p5Strict against the expected sequences. Closed the private process normally. Restored the original stock database and source, checked the source hash, then rebuilt Release. The full binary hash changed on relink. The code section matched the uninstrumented P7 binary byte for byte and the diagnostic markers were absent. The helper and include remain detached from production code.
