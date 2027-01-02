# P6 · Rev 1 observation coverage

**Passed on stock Rev 1 USA for two pending offers.** The diagnostic read
both complete lists before scrolling. Cancellation reopened the same list,
and both chosen models appeared in My Cars after restarting. The trial used
the stock executable with a private modified database and a transferred
1.0 save. It does not cover fresh Rev 1 progression, Europe or PFP4. PFP4
uses the 1.0 code image even on a Rev 1 installation.

## Image and parity checks

The supplied USA Rev 1 play disc extracted to the ignored
`.local/randomiser/rev1/disc` folder. All **4,001 shared and 64 release-specific**
files passed size and SHA-256 checks against the supported disc manifest.
Code generation identified media 33E7B39F and selected `rev1`. A second
private tree at `.local/r6` kept the checkout on 1.0. The private
`.local/releases.json` maps `1.0 USA` and `Rev 1 USA` to the original extractions.

The first full parity run found a missing review note on Fm4BadgeCaptionDraw.
Both owning functions span 0x1F4 bytes, with the hook at +0x18C and the
same hook fingerprint. Their only normalized difference was an earlier load
at 0x822FA6E4 (+0x120) vs 0x822FA1A4 (+0x124). The draw hook still uses the
matrix at r1+0x90. Recorded that difference in the Rev 1 port table without
changing any target or fingerprint. The repeat checked **234 canonical
addresses, both images, no skips**. All nine code-image tests passed.

~~~powershell
.local/venv/Scripts/python -B tools/release_parity.py
.local/venv/Scripts/python -B randomiser-spikes/p6_sites.py ../extracted/fm4 .local/randomiser/rev1/disc
~~~

## Static coverage

I resolved both analyses and headers in memory using
`tools/release_analysis.py` and `tools/code_images.py`. The 1.0 results
matched the checkout's generated analysis and header. Both configurations
resolved **232 distinct addresses**, **104 hook declarations** and **90
guest constants**. Each hook kept its name, register list, context and
return settings. Each address and jump target matched the release map.
The five P5 targets have stored fingerprints and no changed-function flags.

| P5 hook | 1.0 | Rev 1 | Declared input |
|---|---|---|---|
| `Fm4CarPickerScene` | 0x8297F948 | 0x8298AB00 | r3 |
| `Fm4GraphicsOptionText` | 0x823A4780 | 0x823A4410 | context, r1, r3, r4 |
| `Fm4ScreenAnswer` | 0x824E48B8 | 0x824E85F0 | r3, r4 |
| `Fm4ThumbnailRenderStart` | 0x823C6A18 | 0x823C7078 | no registers |
| `Fm4ThumbnailRenderDone` | 0x823C6BA0 | 0x823C7200 | no registers |

The scene hook reads `kFrontendFlowPointer` at 0x82DC36E8 on 1.0 and
0x82DC3828 on Rev 1. The review in
[`rev1.toml`](../config/rexglue/releases/rev1.toml) records 411 matching
sites and the same +0x10 flow field. The base car picker vtable maps from
0x82034114 to 0x820346B4. These records do not establish that a particular
prize scene uses the base vtable.

## Live replay

[Independent layout checks](P6-sites.md) supplied image-specific vtables
and the name caller. The detached [observer](p5_probe.inc) uses
`FM4_P6_REV1_MODELS` on Rev 1 and ignores the 1.0 opt-in there. The two
catalogues have identical keys for these test cars. The diagnostic was
compiled with the private Rev 1 Release build. It ran on a second game
copy with one reward substitution (1257 → 340) and the first two XP
thresholds set to 5 and 10. No Disc 2 or DLC packs were present.

The private `runs/revFirst` session used the stock 1.0 `firstPicker` snapshot.
Both offers appeared in career flow 10 on the Rev 1 picker 0x820346B4.
Times below are local on 2027-01-02.

| Event | Observation |
|---|---|
| 19:01:09.184 | Level 1 returned seven of seven in order 340, 1261, 1374, 1037, 1082, 1061, 1047. |
| Cursor sweep | From centre to left edge then all the way right, name lookups gave 340, 1374, 1082, 1047, 1082, 1374, 340, 1261, 1037, 1061. Caller 0x82360938, parent 0x824FCABC. |
| 19:01:49.830 | Back from confirmation and colour for 1261 produced one re-entry with 340 centred. No acceptance for 1261. |
| 19:02:00.285 | One acceptance for 340. The colour scene owned popup 0x820464BC with matching direct and payload IDs. Child 0x8202B214 followed. |
| 19:02:03.899 | Level 2 returned three of five in order 1110, 1282, 1395. Focus from centre to left then right gave 1110, 1395, 1110, 1282. |
| 19:02:19.345 | One acceptance for 1282 on the same popup type. Each grant produced two thumbnail renders. |

Closed the private process normally and restarted from a copy of its saved
XUID in `runs/revGarage`. Cancelling the main menu exit popup generated
answer 0x7E570002. My Cars (0x8203AFFC) showed Ka, **240SX SE E 275** and
**F40 S 700**. Both name lookups used the same caller as the prize picker.
No offer or acceptance fired on this restart. The separate garage check
is what confirms ownership. Preview, acceptance and thumbnail events all
precede that evidence.

Keep both stock images in the next prototype test matrix. This diagnostic
is Windows-only, uses an explicit local model list and tracks one career
in memory. It is not a launcher feature.
