# P5 · First offer after a scoring race

**Career entry and Event List need different flow values.** The previous
observer missed the first offer after a race. The revised diagnostic
recognizes flow 16 alongside flow 10 and keeps all the reward-specific
query, result, owner and model checks. There is no new production hook.

## Paired runs

Both runs used a private stock USA 1.0 Release build with scripted controls,
a copy of the post-starter Ka and an accelerated database. The level 1
Punto was replaced by the F40 and XP for levels 1 and 2 was 5 and 10.
As in [P7](P7-live.md), races 3134 and 3139 used track 161 for one lap
at time index 0. Braking, cornering and rubberband settings favoured the
player. Each run entered the Class F European Tour via Event List, varied
steering and throttle and won. Both earned 580 XP and two reward notices.
There was no restart between the finish and the first offer.

- In the private `runs/race` trace the selector appeared at 19:00:31
  in flow 16 and the F40 name followed. A capture shows the centred F40.
  The old flow 10 filter emitted no query or offer.
- In `runs/race16` a detour through World Tour (17) and the race menus
  produced no reward events. The picker appeared in flow 16 at 19:09:27.009.
  Six milliseconds later the revised observer reported **340, 1261, 1374,
  1037, 1082, 1061, 1047**. No scrolling was needed. It reported acceptance
  of 340 at 19:09:52.514 and the next list **1110, 1282, 1395** at
  19:09:56.106, still in flow 16. The two lists match the pending-save
  controls in [P5](P5-hooks.md).

## Acceptance before the write

A local watcher hashed the 13 private user files while level 1 was pending.
After seeing the acceptance in the runtime log it copied the whole user
tree to `runs/raceReplay` from 19:09:52.531 to 19:09:52.549. All 13 files
matched the pre-acceptance hashes. The first thumbnail render started at
19:09:53.111. Seven seconds after the copy the original session had changed
ForzaProfile and PlayerDatabase and added Thumbnail_2.xdc.

Two independent restarts used the same game database and fresh caches.

| Save | First ready offer | Outcome |
|---|---|---|
| Copy finished 35 ms after the logged acceptance, `raceRetry` | Level 1, same seven IDs | Chose Mazda 2 (1261) instead, then Nissan (1282) at level 2. |
| Normal close after the write, `raceSaved` | Level 2, same three IDs | No level 1 offer. Left level 2 pending. |

After another restart of the retry branch, World Tour → Change Car showed
only Ka, Mazda 2 and 240SX SE. The F40 was absent. This garage check in
`retryGarage` emitted name lookups for 1261 and 1282 without a prize event.
It exercises a non-prize use of the car selector. A World Tour finish
and the ordinary XP curve remain untested.

This models losing the write by replaying actual pre-write bytes while
allowing FM4 to finish normally. No forced shutdown or partially written
save was needed. The 35 ms interval is one observation, not a timeout to
use for recovery. See [P9](P9-recovery.md) for the independent progress
and ownership evidence a recovery decision needs.
