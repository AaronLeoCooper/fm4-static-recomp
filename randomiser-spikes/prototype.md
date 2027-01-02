# Integrated Randomiser prototype

The launcher prepares rewards in [Launcher.Core](../launcher/Fm4StaticRecomp.Launcher.Core/Randomiser).
[The native host](../src/randomiser.cpp) serves the private file and observes the game's picker.
See the [player guide](../guide/randomiser.md) for setup and recovery.

## Data flow

1. The install selects Standard or Randomiser. The profile records the last accepted type and
   seed. Frontend launches pass through the same Play confirmation. The launcher checks the
   executable for the protocol marker before generating a session. The host checks the code
   image, game folder, history and staged database. A required session with dropped flags
   stops before guest play.
2. Scan installed archives, loose patch assets and completed marketplace packages. Project
   P4-v1 using big-endian lengths and IDs, SHA-256 and the original UTF-8 seed. Reserve the
   seven starter choices up front. Recompute unseen draws from the stored prefix each launch.
   The game reads a private SQLite copy through a read-only HostPathDevice. The first trial
   using MergeTree failed opening the disc manifest. Keeping the game as the device root and
   redirecting just the database resolved that failure. The SQLite file can grow.
3. The shared format in [RewardHistory.cs](../launcher/Fm4StaticRecomp.Launcher.Core/Randomiser/RewardHistory.cs)
   and [randomiser_history.h](../src/randomiser_history.h) uses an FNV-1a checksum over canonical
   ASCII lines, including LF. The header stores FM4-R1, XUID, Base64 seed, mode and catch-up flag.
   Each row holds status, refill count and ordered IDs. Status −2 is projected, −1 is reserved,
   zero is displayed and a positive value is an accepted model ID. A nonzero refill count starts
   a new cycle using that many trailing IDs. The first real driver picker after a known transition
   can reserve earlier levels. The career flow, picker and ready result must match before a
   display is recorded. Runtime updates replace the history through a sibling temporary file.
4. Keep history in the XUID folder for selected imports and moves. Launcher ZIP backups
   add a record binding this history and both opaque save files by SHA-256 at backup time.
   Restore the whole stamped profile or extract a complete backup before importing.

## Windows checks on private copies

- Stock 1.0 Disc 1, seed `RacerPro`. Opened the seven-car level 1 picker, selected 251
  and saw three level 2 choices in query order 1172, 1297, 1279. Reopened with a different
  profile name and all four Disc 2 packages. The same three IDs and order returned. The
  unobserved level 3 projection changed from four to five cars. See private runs protoB and protoC.
- Rev 1 USA with the transferred secondPicker career, seed `Double964`. The first observed
  picker was level 2. Level 1 became a virtual reservation. Accepted 1358, a Ka already
  in the garage. After a full restart My Cars showed two Kas and the F40. The first and third
  thumbnails matched. A separate simulation paired the accepted history with the pre-write
  save. Level 2 reopened with the same 1358, 1244, 1273. Choosing 1244 replaced the acceptance
  and produced a different third thumbnail. See protoRev, protoRev2 and protoRetry.
- PFP4 Vanilla, full private content, seed `RacerPro`. Standard and Harder AI returned
  the same seven projected IDs. Harder AI used a separate copy with its own tunables and
  database. It recorded acceptance of 440 and five choices at level 2. See protoV and protoHard.
- The packaged Windows launcher started the imported RacerPro profile through
  `--skip-launcher` on a private stock 1.0 install with Disc 2. It reproduced the pinned
  three-car level 2 list, returned exit code zero and removed the session layer.
  The shared database matched the original extraction. Extracting the launcher's backup
  and importing the selected XUID into a different store restored byte-identical history.

These checks establish a visible duplicate and a replay on an older save. They do not
supply a machine-readable last-paid index or independently verify ownership for the
observer. It never grants cars, infers ownership from thumbnails or marks a claim paid.
Test a real interrupted multi-file write, normal World Tour and Rev 1 race progression,
other platforms and the remaining starter candidates before treating this as a release.
