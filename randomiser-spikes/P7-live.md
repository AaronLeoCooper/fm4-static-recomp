# P7 · Actual Vanilla reward milestones

**Complete on 1.0.** Used a separate copy of the uninstrumented checkout 1.0 build, private Vanilla standard AI fixture and a copied post-starter Ka save. All gameplay tests are serialised. All three projected groups matched their actual level 5, 10 and 19 offers. The generated base list also took all five slots at 10.

The baseline preserved reward group numbers, reward rows, sort keys, caps and all DLC patches. Both runs used accelerated progression. The second changed only level 10 base rewards relative to the first.

## Conditions

Used the saved stock Ka after starter selection on a fresh private Vanilla copy. Staged the save and lowered the first 19 XP thresholds on a private copy. The private native.py changed races 3134 and 3139 to one lap of track 161 at time index 0, adjusted AI braking and cornering ranges and rubberband torque cut. XP is 5 × ID through 19. All prize rows, caps and IECars compared equal to the pristine base. The game showed the Ka as E 274, and the Class E European Tour accepted it. The Class F tile indicated eligibility but attempted reconfiguration failed.

The first scripted win using constant throttle left the career at level 0 with zero CR. A second win on the same circuit with varying steering and throttle paid 390 CR plus 50 CR for feats. The XP screen showed 390 XP and a 50% bonus to 585 XP, reaching driver level 19. This does not isolate the precise reason the first attempt earned nothing. These runs used no human input.

## Actual milestones reached

The private earn.log contains exactly 19 driver reward notifications before the first picker. n1, n5, n10 and n19 show the numbered messages. At the first car, queueStart shows the Punto, not the earlier substituted Ferrari. The XUID copy pending1 verified 12 stable files. Closed the unmodified 1.0 game here for the separate P5 run. The following replays verified the actual screens.

## Pending reward checkpoint

Queue reopened on Punto. Sweeps recorded for levels 1–8. First five including the native level 5 DLC list matched the helper. Levels 1–7 claimed. Stopped runner before confirming 8, cleared inputs, saved through8.log and closed normally. Both compact8 and closed8 have 19 stable XUID files. See RESUME.md. At the pause, levels 10 and 19 had notifications only.

## Reload at level 8

Reopened the saved queue directly on the Mustang Mach 1 at 8. The archived through8.log matched every expected centre-to-left-to-right sequence at 1–8. The repeated level 8 and levels 9–10 matched again in the new session. The actual level 10 screen showed Fresh Design with the Scirocco GT centred. Verified the five model lookups from left to right as Giulietta, Mazdaspeed 3, Scirocco GT, Veloster Turbo and RCZ. No Clubman lookup. This matches the group 10 projection including both DLC packs and the five-car cap. Saved the stable native10 checkpoint before selecting the RCZ. The game advanced to 11.

Verified the complete run with p7_catalogue.py against through8.log (1–8) and through19.log (8–19). All 19 groups had a full centre-to-left-to-right sweep with no missing model or excluded-model hits. At 15, five survived including the Nova SS 396 at centre. At 19, Ultimate Hot Hatch showed Mugen Civic, Golf R, Focus ST, RS3 Sportback and Focus RS. The two key-900 cars occupied the same positions as the projection. This establishes repeatability in these runs only. The Mégane, Leon and Scirocco R were absent. Confirming the DLC Focus ST ended the queue, added a twentieth thumbnail to the copied save and returned to Play Career. Kept native10, native15, native19 and claimed19 under the private P7 snapshots. The traces are English model lookup sequences with screen captures, not direct reads of the in-memory IDs.

## Generated base rows at actual level 10

After a clean exit, native_priority.py verified the original patch rows and staged a fresh cache and native10 copy. Only the five level 10 base choices differ between the two accelerated databases. See [P7 catalogue](P7-catalogue.md) for exact keys and IDs.

The replay retained the Fresh Design category. From left to right the picker showed **512 TR, Diablo SV, smart fortwo, Enzo Ferrari, 360 Modena**. The string sequence in priorityNative10.log was fortwo → Diablo SV → 512 TR → Diablo SV → fortwo → Enzo Ferrari → 360 Modena → Enzo Ferrari → fortwo. The three competing patch models did not occupy a slot. Confirming the smart brought up the original level 11 Delta Integrale EVO. The stable claimedSmart10 snapshot has eleven thumbnails. Thumbnail_11.xdc is byte-identical to the earlier P1 smart Thumbnail_3.xdc in the archived three-car save (SHA-256 03564D2B961641D0FBB761F4BA70EE96A315F7BB63FA7EA701A52C56FB84D23E). The P1 garage was checked after reboot. This native priority run ended at level 11 without another garage visit.

After closing Vanilla, rolled back all three stages in reverse order. The base and sixteen merge databases matched the fixture. Independently rehashed all 16,300 original files against fixture.sha256 with zero mismatches.

## Decision

Use a session-specific base schedule for the next 1.0 prototype. For each level, count the intended eligible cars, pin the cap to the intended width and choose distinct sort keys before every competing patch entry. Check row IDs across all installed patches. Recheck eligibility and merge ordering when content changes. Use the game's ordinary claim path. The result covers this Vanilla installation and these key ranges. It does not establish a universal tie-breaker or validate normal XP pacing, other patch sets or Rev 1.
