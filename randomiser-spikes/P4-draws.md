# P4 — Deterministic draws

**Status** — The expanded synthetic spike passed all 16 tests twice on
Windows with Python 3.13.18 and `PYTHONHASHSEED` set to 7 and 31.

## Checks following the starter control

- [P2](P2-starters.md) observed seven choices while `IECars` lists eight.
  In a synthetic pool of 14 models with eight eligible starters, only the
  seven offered starters were reserved. The unused eighth remained available
  for the next seven-choice prize. Six eligible models plus duplicate mappings
  failed without generating a partial screen. Skip Intro replay reserved the
  same seven without displaying a starter or awarding a car.
- For six or eight candidates with an assumed visible width of five, only
  five slots counted against the current cycle. These are [P1](P1-content.md)
  scenarios. P1 confirmed the configurable cap in the stock seven-to-five test.
- After a seven-car starter and seven-car first prize, a restart preserved
  three pending choices even when the expanded catalogue allowed five.
  The next screen used five newly available models. All four offers remained
  in the history exactly once.

**Gap fixed** — The first prototype silently treated every gap in reward
IDs as a skipped career segment. A level counter that jumps by two could
therefore turn an owed prize into a virtual reservation. The prototype now
requires consecutive offers unless the caller explicitly sets
`reserve_skipped=True` for a known activation, re-entry or Skip Intro.
Even that flag cannot advance beyond a pending offer.

The caller must still distinguish an actual queued prize from a missed
career segment. If a restart returns to an earlier already claimed screen,
the prototype rejects the mismatch. Determining whether a claim reached
the game save requires [P3](P3-persistence.md) evidence.

## Results

- The same seed, reward sequence, widths and content history produced the same
  ordered choices, regardless of input order or which option the player claimed.
  Replaying skipped draws through reward 20 reproduced reward 21 in an unchanged
  catalogue. A second test skipped several groups of variable widths and restored
  both pending and claimed snapshots along the way.
- All 3,640 fixed-pool screens and 1,024 two-screen transitions across subsets
  of four models kept each screen unique and avoided repeats until exhaustion.
- A five-option pending offer remained intact when the normal width shrank to
  two. Removing three required models blocked opening and claiming, including
  claiming an installed model. Restoring those models unlocked the original
  offer. Once claimed, the next draw used the new catalogue and width.

**Displayed offers alone can lose information.** In a synthetic example,
`Seed10` skips a one-car starter and sees car 2 on the first prize screen.
The timing of installing car 3 changes the following draw.

| Car 3 installed | Virtual starter | Visible first prize | Next prize with all three cars |
|---|---|---|---|
| Before starter replay | 3 | 2 | 1 |
| After starter replay and first prize | 1 | 2 | 3 |

Save the current cycle's used IDs or enough history to reconstruct them,
including virtual reservations. Replaying old draws from today's catalogue
can change the next offer. Use the original seed, version, reward position,
ordered displayed offers and pending status alongside that state.

## How to run

Run `python -B -m unittest discover -s randomiser-spikes -p test_p4_draws.py -v`
from the checkout. The [model](p4_draws.py) and [tests](test_p4_draws.py)
use only the Python standard library and synthetic data.

## Dependencies

[P1](P1-content.md) found candidate counts above the level cap and catalogue
flags that do not reflect installed assets. Pass the effective choice count
and eligible IDs into this model. Neither raw row counts nor the cap alone
establish a screen's width. [P3](P3-persistence.md) has no confirmed source
of all declined choices from the garage. Preserve the complete ordered
screen and its pending status, even when installation changes its normal width.
The game must be able to present this saved width when all required cars are
available. This remains a live test.

## Prototype choices and limits

The prototype uses SHA-256 to rank a version tag, length-prefixed UTF-8
seed and two big-endian unsigned 32-bit IDs (reward and car). Car ID breaks
ties. The fixed UTF-8 vector in `test_p4_draws.py` uses Python whitespace
trimming without case folding or Unicode normalization. Agree on the exact
trimming rules and hash before porting to another language.

The temporary in-memory JSON snapshot includes a version prefix and CRC32
for accidental damage. Tests reject a changed version and a truncated
payload. This probe does not validate arbitrary edited input, write TOML,
test atomic disk updates or reconcile a claim with a game save. No game,
launcher integration or cross-platform runs were part of P4.

## Model under test

- Reward 0 is a starter draw over the eligible subset. The caller supplies
  consecutive reward IDs, each screen's actual width and available car IDs.
- On explicit catch-up, replay skipped IDs as virtual reservations using the
  available pool and widths at that point. Reserving a skipped starter is a
  prototype assumption. The game controls carousel placement and eligibility.
- A pending offer is authoritative. A player must restore missing cars before
  claiming. New cars only affect draws that have yet to be generated.
- If a screen spans a pool refill, take the remaining unused cars first, then
  refill with other cars. Only that second group counts against the new cycle.
  If the entire eligible pool is smaller than the screen, fail without a draw.

## Live comparison from P0 and P1

The stock accelerated run queued rewards 1 then 2 and saved the first claim separately. The same unclaimed reward 2 reappeared with three cars or five depending on the Disc 2 packages at boot. The five-car cap is therefore not a reliable reservation count for this screen. Cache the three actual offered IDs when shown on Disc 1. On reload with new content only future draws may grow. The synthetic prototype does not obtain this boundary from the game.
