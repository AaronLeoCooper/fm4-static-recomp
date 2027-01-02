# P6 · Additional P5 sites on Rev 1

**Offline result** — 4 of 35 distinct 1.0 addresses have exact Rev 1
entries. The five existing hook declarations in [P6](P6-rev1.md) resolve,
including the generic answer callback below. The new list and grant sites
still need independent identification on Rev 1.

| Site | 1.0 | Rev 1 | Recorded evidence |
|---|---|---|---|
| Shared picker vtable | 0x82034114 | 0x820346B4 | Two references |
| My Cars vtable | 0x8203AA4C | 0x8203AFFC | One reference |
| Splash vtable | 0x8204649C | 0x82046AD4 | One reference |
| Generic screen answer | 0x824E48B8 | 0x824E85F0 | Function fingerprint |

None of the eight additional sites had a mapping.

- Picker slots +0xF8, +0x90 and +0x74 resolve on 1.0 to 0x82508190,
  0x8297A0E8 and 0x825361E0 respectively.
- List, provider and query vtables are 0x8204D1EC, 0x82054D74 and
  0x82055A54. The name parent is 0x824F88AC and the call site is 0x825086F0.

The grant popup 0x82045E7C and payload copy 0x825F2AD0 also lack entries.
The mapped generic answer did not fire on the two 1.0 prize confirmations.
Keep the diagnostic gated to 1.0. A mapped picker vtable alone does not
verify Rev 1 slot targets or object layout.

Checked the 0x82-prefixed addresses in [P5 hooks](P5-hooks.md) and
[P5 claim](P5-claim.md) plus the eight sites above with the private
`.local/randomiser/rev1/check.py` and the raw [port table](../config/rexglue/releases/rev1.toml).
No executable, build or gameplay checks were performed.

## Result and row access

Checked the result vtable 0x820D273C, count method 0x8284CA80, column helpers 0x8284E070 and 0x8284D258, key search 0x824F5C18, readiness helper 0x82837C08, wrapper 0x8265B8E8 and source initializer 0x82674CA8 after the initial survey. None has an exact entry in the port table. These checks can overlap the original 35 addresses. Verify the Rev 1 object layout independently before interpreting any of these fields.
