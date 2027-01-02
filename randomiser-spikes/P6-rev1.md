# P6 · Rev 1 observation coverage

**Offline checks complete.** All five [P5](P5-hooks.md) callbacks resolve
for both code images. Rev 1 runtime compatibility remains unverified and
the current diagnostic explicitly disables logging there. Keep Rev 1
Randomiser support off until a Rev 1 build reproduces the offer and claim
observations. No game launches, builds or profile access in this spike.

## Local inventory

The project’s `tools/code_images.py` matched the original Disc 1 extraction
and the private live fixture to 1.0 USA by `default.xex` SHA-256. Both the
launcher game folder and the private Vanilla fixture matched Project Forza
Plus 4 1.3, also code image 1.0. The checkout and installed 0.4.0 generated
trees each select 1.0. No Rev 1 translation was present in either tree.

`config/supported-discs.json` identifies Rev 1 Europe (media ID 42C67824)
and USA (33E7B39F) as the two supported sources of code image `rev1`.
A modded install from either disc still uses 1.0 code.

## Baseline checks

- `python -B tools/release_parity.py` passed its table checks for 234
  canonical address records. It explicitly skipped disc verification because
  `.local/releases.json` is absent.
- `python -B -m unittest discover -s tools/tests -p test_code_images.py`
  passed all nine tests. They cover image selection, address rewriting and
  synthetic code normalization. They cannot validate any Rev 1 instruction.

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

The [P3](P3-persistence.md) Quick Race query control, XP bars and World
Tour event hooks all resolve. The proposed list submission at 0x82665FC0,
caller 0x82508B20, call site 0x82508D0C and unnamed selector vtables
0x8203428C, 0x8203441C and 0x820397B4 have no canonical port entries.
They each need separate identification if selected for a new hook. A
constant address shift would be unreliable even between the five sites above.

The private check can also look up new 1.0 addresses without touching
the active build. Run from this checkout with Python 3.11 or newer.

```powershell
python -B .local/randomiser/rev1/check.py 82DC36E8 82034114 82665FC0
```

For the results of checking the additional list and grant targets, see [P6 sites](P6-sites.md).

## What remains

1. A stock Rev 1 Disc 1 extraction is needed for instruction checks. With
   both stock images in `.local/releases.json`, run `tools/release_parity.py`
   under the project's development Python environment. The current Python
   lacks the optional Crypto and Capstone modules. Confirm that the report
   names both images and that no image check was skipped.
2. The [probe](p5_probe.inc) returns immediately from `ProbeModels` on
   other images, leaving its model and name lists empty. Preserve this
   guard until a separate diagnostic can check the Rev 1 scene layout,
   localization keys, caller addresses and prize-specific object fields.
   The declared hook registers alone cannot verify those details.
3. Repeat the isolated first and second offers, cursor and cancel controls,
   unrelated popup, claim and reload on Rev 1. Compare actual ordered IDs
   and selected IDs against the visible choices. A thumbnail or dialog
   callback alone cannot establish a saved claim.
