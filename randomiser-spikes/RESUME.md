# FM4 Randomiser follow-up spikes · 2027-01-02

See the [implementation plan](../RANDOMISER_PLAN.md) for the recommended design and next experiment.
All live tests used private game and save copies on Windows. The diagnostic has been removed
from the checkout build. The installed release and real profile were left intact.
Preserve the ignored `.local/randomiser` tree when resuming on the test machine.

## Prototype update

The [integrated prototype and live checks](prototype.md) supersede the detached-probe status
below. Follow the [player guide](../guide/randomiser.md) to try it. Do not install the P5
diagnostic over the production observer.

## Decision

**Use the hybrid on the two tested stock images.** Build a per-session reward schedule in a private base database. Let FM4 display, grant and save the car. Observe the ready offer once, record acceptance separately, then reconcile ownership with the saved garage. Acceptance can precede any change to the save. Keep the model order and width stable across content changes while recalculating row IDs.

| Spike | Findings |
|---|---|
| [P5 observer](P5-hooks.md) and [claim](P5-claim.md) | Read all ordered car IDs before scrolling. Cancel and re-entry did not duplicate a draw. Distinct claims identified the selected car. F40 and 240SX were both present after a restart. The acceptance event alone cannot establish that the save completed. |
| [P5 race and recovery](P5-race.md) | Event List rewards used flow 16. The original flow 10 observer missed them. After a second scripted win the revised diagnostic saw both lists. A copy made immediately after F40 acceptance reopened level 1 and allowed a different choice. The completed save reopened level 2. |
| [P6 Rev 1](P6-rev1.md) and [sites](P6-sites.md) | Rev 1 USA passed all 4,065 manifest files and both-image parity. Two pending lists matched cursor sweeps. One cancel, two acceptances, one unrelated exit dialog and both cars in My Cars after reboot matched expectations. |
| [P7 live](P7-live.md) and [catalogue](P7-catalogue.md) | All 19 actual Vanilla offer sweeps matched predictions under accelerated progression. Five generated rows won all five slots on the real level 10 offer with untouched DLC patches. The smart was accepted and its thumbnail matched the earlier garage-confirmed smart. |
| [P8 overlay](P8-overlay.md) | A real Vanilla level 10 choice stayed at three after adding DLC. Missing car 1463 blocked generation. Restoring it reproduced the database. The game accepted 1463 and reopened at level 11 with newly available 1285. |
| [P9 recovery](P9-recovery.md) | A detached Launcher.Core probe preserved selected saves with their bound history. The current picker still drops root history. Write failures and duplicate ownership were tested in a separate model. |

## Cleanup and replay evidence

- The follow-up sessions under `.local/randomiser/runs` all closed normally.
  The checkout is back on uninstrumented 1.0 Release. Its source and both private
  stock databases match the originals. All 16,300 Vanilla fixture files reverified.
  The disposable P8 game copies retain their final generated layers. Keep them
  separate from the pristine sources. The original Rev 1 extraction is
  `.local/randomiser/rev1/disc`. The separate ignored build in `.local/r6` has
  the Rev 1 diagnostic for flow 10. Rebuild from current probe sources before
  testing flow 16 there. No live process remains.
- [Trace checks](test_live_traces.py) cover the two-image sweeps, negative
  controls, post-race, snapshot and content-change replays. See the individual
  notes for the private archive names and exact test conditions.
- P5 source matched its original SHA-256. The normal Release rebuild had no probe markers and its executable code section matched the saved pre-probe build. The private stock DB again matches the original extraction. The private live folders p5Garage, p5Events, p5Disc2 and p5Strict retain the controls and logs. The earlier raw claim log is p5/claims.log. For another diagnostic build follow P5-hooks.md. Choose fresh archive names.
- P7 is fully rolled back. The base and 16 merge databases matched, and all 16,300 original files passed SHA-256 verification. **Do not rerun the historical rollbacks.** The private p7 directory contains through8.log, through19.log, priorityNative10.log and stable snapshots including native10, native19, claimed19 and claimedSmart10.
- Serialise live sessions. Keep raw logs, saves, game data, translations and binaries private. The snippets below target local copies. Never switch the installed Normal configuration for these tests.

## Remaining work

1. Identify independent saved reward progress and garage instance counts. Test an already-owned model and ambiguous partial saves. The live snapshot test covers a lost write before either main file changed. No automatic save parser was added.
2. Repeat a scoring race on Rev 1, and check a World Tour finish and normal XP progression. Rev 1 used a transferred 1.0 save. PFP4 uses 1.0 code even if installed from Rev 1.
3. Connect the observer, stored reservations, preflight, selected-save import and session database in one prototype. Current probes pass observations between steps explicitly. The launcher remains unchanged. No final language or persistence format was chosen.

## Initial pass

The initial pass used the 1.0 checkout on the `randomiser-plan` branch. See [issue #218](https://github.com/i2kiselev/fm4-static-recomp/issues/218) for upstream discussion.

| Spike | What the test established |
|---|---|
| [P0 · F40](P0-f40.md) | Stock offered, granted, saved and drove the replacement. Vanilla standard and Harder AI both granted it on a transferred pending save. Stock progression was accelerated for the successful race. |
| [P1 · content](P1-content.md) | Installing Disc 2 expanded an existing offer from three to five. The Civic survived restart. Restoring the original visible count of three as the cap with Disc 2 present reproduced all three original cars. Lowering the level 1 cap removed the final two candidates. |
| [P1 · DLC projections](P1-remap.md) | Vanilla took the first five sorted eligible cars in the tested lists. Five low keys in the base table filled all slots against competing patch rows. A DLC smart supplied by the base table and a patch-supplied GTO both survived reloads. Groups 5, 10 and 19 were tested at level 2 by exchanging group numbers. |
| [P2 · starters](P2-starters.md) | IECars alone changed the centre car to the ix20. It saved and entered City Car Open. Changing only the level 0 prize left all seven starters unchanged. |
| [P3 · persistence](P3-persistence.md) | An identical unclaimed save offered the F40 or Fiat according to the current database. A category lookup fired before the next offer was shown. The launcher picker can omit a root history file on import. |
| [P4 · draws](P4-draws.md) | All 16 synthetic tests passed twice. Keep the original seed, version, ordered displayed choices, pending status and virtual reservations. Catch up only on known mode transitions or Skip Intro. |

## Reusable checks

From the repository root, run the spike tests and code-image tests. Private archive comparisons skip when absent.

```powershell
python -B -m unittest discover -s randomiser-spikes -p 'test_*.py'
python -B -m unittest discover -s tools/tests -p test_code_images.py
.local/venv/Scripts/python -B tools/release_parity.py
.local/venv/Scripts/python -B randomiser-spikes/p6_sites.py ../extracted/fm4 .local/randomiser/rev1/disc
```

The last two commands need both extractions and the analysis environment
with pycryptodome and Capstone. Without `.local/releases.json` parity checks
tables only. Check that both code images are named.
The [profile import probe](p3_profile_probe.ps1) needs a Release build of Launcher.Core.
The [content inspector](p1_content.py) and [catalogue helper](p7_catalogue.py) use locally supplied files.
The [Windows observer](p5_probe.py) temporarily edits the checkout. Follow [P5](P5-hooks.md) for installation and restoration.

## Local replay

The archive names, session scripts, save snapshots and logs below refer to the original
private workspace. They are excluded from Git. A fresh clone needs its own extracted game,
isolated state and equivalent checkpoints before replaying the live tests.

Preserve the ignored .local/randomiser tree. Under live/snapshots the useful stock XUIDs are ka, firstPicker (unclaimed level 1), secondPicker (claimed F40 and pending level 2), f40Drive and civic. See live/manualKa for the hand-driven result. Use the following only when no game process is running. Choose a new archive name each time. No prior run is deleted.

~~~powershell
Get-CimInstance Win32_Process -Filter "Name='fm4_static_recomp.exe'" | Format-List ProcessId,CommandLine
$live='.local/randomiser/live'
& "$live/fork.ps1" -Archive unusedName -From firstPicker -Variant p0 -FastXp
python -B "$live/sprint.py" stock
& "$live/session.ps1" start -GameArguments @('--audio_mute=true','--fm4_skip_intro=true','--fm4_log_strings=true')
~~~

Wait 7 seconds for the title, press A, wait 6 seconds and press A on Play Career. Pending rewards reopen directly. Use & "$live/session.ps1" press A or shot name -Wait 2. Use holds of 0.12 seconds for individual directions. To exit after saving, verify the private game command line and call CloseMainWindow on that process. Never close an unrelated session. The stop action force-kills, so prefer normal exit.

The private content/diagnose.py and live/vanilla.ps1 are separate. Never switch the installed Normal mode. Keep captures, saves, game files and logs ignored.
