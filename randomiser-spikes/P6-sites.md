# P6 · Prize selector and grant sites on Rev 1 USA

**The six object types the observer follows have Rev 1 counterparts.** The
stock USA binaries use the same offsets along the tested query, row and
popup paths. An alternate colour model is too short to read its ID safely.
Check the model type before interpreting the preview. See [P6](P6-rev1.md)
for image parity and runtime evidence.

The earlier table-only survey resolved 4 of 35 distinct 1.0 addresses.
It covered the shared picker, My Cars, splash screen and generic answer
handler. This pass used **both stock executables**. The addresses below
are diagnostic findings and do not add production hooks.

## Recheck with private files

Run the [site check](p6_sites.py) from the repository root with the
development environment used for image parity. Pass the unmodified stock
roots, in order. The check reads the two model catalogues in immutable
mode, uses the existing port analysis in memory and writes no port table.

```powershell
.local/venv/Scripts/python -B randomiser-spikes/p6_sites.py ../extracted/fm4 .local/randomiser/rev1/disc
```

The check identified **1.0 USA → Rev 1 USA**. All 13 model and name triples
for levels 1–2 plus the F40 matched despite different database hashes.
It matched 10 vtables by reference, 14 method slots, 9 direct transfers and
27 normalized bodies, including four short routines without PDATA.
Supplying the 1.0 root twice failed as expected. Normalization masks relocated
addresses and external branches. Slot and transfer checks independently
verify the destinations used by the observer. The field review below
also used the project disassembler.

## Object identities

| Object | 1.0 vtable | Rev 1 vtable | Rev 1 evidence |
|---|---|---|---|
| Picker | 0x82034114 | 0x820346B4 | Two matching references and five slots |
| List | 0x8204D1EC | 0x8204D82C | One matching reference |
| Provider | 0x82054D74 | 0x820553B4 | Two matching references |
| Query source | 0x82055A54 | 0x820560A4 | Two matching references and row method |
| Result | 0x820D273C | 0x820D2EDC | Count and column methods, stores at 0x8285D59C and 0x8285DCAC |
| Colour | 0x82027614 | 0x82027E34 | Store at 0x824C0C74, update and setup slots |
| Preview model | 0x820304DC | 0x82030A4C | Store at 0x8250C0A0 in colour setup |
| Confirmation | 0x8202804C | 0x8202886C | One matching reference |
| Grant | 0x82045E7C | 0x820464BC | Store at 0x825E43D0 and payload copy slot |
| Grant child | 0x8202A88C | 0x8202B214 | Update and setup slots |
| Exit dialog | 0x82024B6C | 0x820250BC | Setup slot at +0x14 |
| My Cars | 0x8203AA4C | 0x8203AFFC | One matching reference |
| Splash | 0x8204649C | 0x82046AD4 | One matching reference |

Three additional selector tables at 0x8203428C, 0x8203441C and 0x820397B4
map by references to 0x8203482C, 0x820349BC and 0x82039D44. Their roles
remain unconfirmed. The shared update at 0x825DD6F8 moved to 0x824E92E8.
The latter branches to 0x82519578 on both the picker and confirmation
paths. It also occurs on the exit dialog.

## Offer path on Rev 1

1. Picker setup at 0x82513CB0 loads the list and provider from +0x16C
   and +0x174, calls slot +0xF8 (0x8250D230), stores the result at
   +0x178 and passes it to +0x90 (0x829856B0). Slot +0x74 resolves to
   0x8253B4C8. The call at 0x8250D790 submits to 0x8266B908. The earlier
   candidate 0x82508B20 maps to 0x8250DBC0 and also submits there at
   0x8250DDAC. A submission alone cannot establish which list appeared.
2. Source initialization at 0x8267A4C8 zeros the range at +0x20/+0x24.
   Its +0x78 member calls 0x82660E28, which initializes the string at
   member +4. This puts the long query pointer, length and capacity at
   source +0x7C, +0x8C and +0x90.
3. Source slot +8 (0x82675098) passes the range to 0x824FDD30. That
   function uses 0x824F9CC0 to search 48-byte records by key and returns
   **record +4**. Its caller loads the worker from +4 relative to this
   return value, hence **record +8**. The readiness helper 0x8283E1A0
   checks worker byte +8 and accesses the result at +12. The alternate
   ordering flag at returned pointer +0x28 is record +0x2C. Skip
   unfinished results and alternate ordering.
4. Result slot +0xA0 (0x828534C0) divides the +0x1C minus +0x18 byte
   difference by eight. Slot +0x48 (0x82854AD8) loads a pointer from
   each eight-byte entry and advances 48 bytes per column. The decoder
   0x82853C30 takes type 2 from the 64-bit value at +8. For the small
   positive IDs tested, the high word is zero and the low word is +12.
   The wrapper 0x826616D8 stores the index at +8, a different field.

## Preview, acceptance and controls on Rev 1

The colour constructor grew from 260 to 268 bytes. Both versions clear
+0x168. Colour setup at 0x8250BA70 checks the byte at +0x1F4. On the
zero path it allocates 0x30 bytes, stores the ID at object +0x28 and
assigns the object to screen +0x168. **The other path allocates only
0x28 bytes.** The same distinction exists on 1.0 at 0x82507038. A
readable address does not establish that a model field exists.

The cleanup routines at 0x8298A320 and 0x8298C810 handle reciprocal
popup links +0xB4/+0xB8. Grant slot +0x14 points to 0x825F90D0.
When +0xC0 is non-null, it copies payload +8 and +12 to +0x160 and
+0x164, then branches to 0x825F55F8. The latter forwards those fields
in r5 and r6 to 0x82432FC0. This supports the dual-field check in
[P5](P5-claim.md). Static inspection cannot show which path ran or
whether ownership survived a save.

The text routine 0x82360908 saves the parent address at the new stack
pointer +0x58. The virtual call returns to 0x82360938. The previous
parent 0x824F88AC aligned to 0x824FCABC inside a changed function.
The direct call at 0x824FCAB8 still targets 0x82360908. Use name hits
as cursor controls only. The separate generic answer hook at 0x824E85F0
is useful for the exit dialog.
