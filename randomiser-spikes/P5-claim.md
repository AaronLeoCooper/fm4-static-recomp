# P5 · Claim dispatch

**Stock 1.0 observed.** Both accepted prizes exposed the selected ID on
the same popup type. Cancellation omitted this transition. No `P5 answer`
event appeared on any of the three paths. Use the popup as a candidate
signal for an acquisition in progress. The [garage control](#garage-control) verified both claims after a restart.

## Confirmation trace

The private `.local/randomiser/p5/claims.log` recorded flow 10. Times are local.

| Action | Confirmation closed | Following popup | Model | Thumbnail renders |
|---|---|---|---|---|
| Cancel F40 | 17:31:34.402 | None, colour picker retained | — | 0 |
| Accept F40 | 17:32:11.582 | 17:32:11.662 | 340 | 2 |
| Accept 240SX | 17:32:33.792 | 17:32:33.873 | 1282 | 2 |

The car picker (vtable 0x82034114) led to the colour scene (0x82027614).
Reading the pointer at colour +0x168, then the word at +0x28, tracked
340, 1261 on an abandoned choice, 340 again and 1282. This reports a
selection before confirmation. The colour scene's +0x204 was short-lived.
Its update 0x824FBC80 clears that field. The confirmation popup 0x8202804C
and car picker share update 0x825DD6F8, so update address alone is ambiguous.

Both acceptances exposed the model at +8 through the colour scene's +0xBC
pointer on the frame the confirmation closed. About 80 ms later, the colour
scene's +0xB4 pointed to a new popup (0x82045E7C). The popup held the same
model directly at +0x160 and through +0xC0 then +8. Its own +0xB4 then led to
the nested 0x8202A88C scene. The ID repeated across samples. Count the
transition once, and do not key it solely by pointer address. This run reused
both colour and confirmation objects' addresses.

## Most useful next trace on 1.0

The translated constructor at 0x825DDC80 installs 0x82045E7C and zeroes
+0x160. Its normal update 0x826387C0 immediately returns. A stronger
candidate is **0x825F2AD0**. For a non-null +0xC0 pointer it copies the
payload's +8 and +12 words to +0x160 and +0x164. It then transfers to
**0x825EEF88**, which forwards those fields in r5 and r6 to 0x8242FB38.
The field layout matches the live trace. No entry hook has confirmed execution.

Check r3's vtable at 0x825EEF88 against 0x82045E7C and record r3 +0x160,
the parent vtable, and the pending reward ID. Compare an acceptance, cancellation
and ordinary purchase before assigning prize semantics. Check whether the
colour +0xBC and popup +0xC0 pointers actually match. The trace currently
shows matching payload values only. [P6 sites](P6-sites.md) maps the
corresponding Rev 1 popup and payload routines for the diagnostic.

## Timing controls

In the archived stock `driveF40` log the first A press was at 16:15:54.080.
The confirmation prompt and a saving label were looked up at 16:15:54.090.
The second A arrived at 16:16:01.989. A different content-saving label
followed 84 ms later. Two thumbnail renders completed at 16:16:03.149 and
16:16:03.599. A saving label lookup can precede the answer by several seconds.

The archived `manualKa` F40 claim also shows two renders, followed by a
lookup for the next prize category. Configuration comments describe two
thumbnail sizes for both cars and paint. Two renders can belong to one
selection and neither proves a durable garage update.

## Generic dialog path ruled out for the observed confirmations

- The callback thunk at 0x824E7C18 loads its screen and action from +8 and
  +12, then transfers to 0x824E48B8 (`Fm4ScreenAnswer`). The host handles
  the main menu's own exit answers before guest code runs.
- Guest code stores the action at screen +0x1C8 and +0x1BC and passes
  screen +0x1B8 to 0x829830D8. That helper has 57 direct calls from 52
  generated functions. A call by itself carries no prize-specific meaning.
- With both screen +0xB8 and +0xC0 populated, the indirect call at
  0x82983144 targets slot +0x74 of the object referenced by screen +0xB8.
  It receives the screen in r5 and the payload in r6. For the answer path
  the action is at r6 +4. The callee address is resolved at runtime.
- The cleanup routines at 0x8297F150 and 0x82981998 clear a pair of
  reciprocal pointers, consistent with parent +0xB4 pointing to its popup
  and child +0xB8 pointing to the owner.

The host's exit dialog uses actions 0x7E570001 and 0x7E570002. Those
remain useful controls for the answer hook. No reward should be inferred
from this generic path.

## Garage control

Restarted with the same private save after both acceptances. My Cars showed the 240SX SE and F40 next to the original Ka. The separate exit-to-desktop popup produced the expected cancel action 0x7E570002. See [P5 live](P5-hooks.md) for captures and timing. This verifies the outcomes of those two claims across a restart. The exact point at which a write becomes durable remains unmeasured.
