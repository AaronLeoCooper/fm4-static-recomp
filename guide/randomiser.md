# Randomiser prototype

[Back to the README](../README.md)

Choose **Randomiser (prototype)** under **Game Type** during setup or in **Settings → Career Rewards**.
Standard is the default. With Project Forza Plus 4, choose **Vanilla** under **Career Mode** first.
Either Harder AI setting works with Vanilla. Use a matching launcher and game build from this branch.
Try a separate profile and keep a backup before switching an existing career.

## Playing a seed

1. Name your profile before its first Randomiser launch. The name, trimmed at both ends and
   case-sensitive, becomes its seed. Rename the profile later and the seed stays visible beside
   its name in the launcher.
2. Play Career as usual. A fresh career gets seven starter choices from the stock city cars and
   the ix20. Skip Intro keeps its existing starter. The level 1–50 pickers draw across classes
   from installed models with usable car assets. Install Disc 2 and DLC through **Content**.
   Locked unicorns, the placeholder and the two showcase-only models are excluded.
3. To compare runs, use the same seed, game build and content at the same reward milestones.
   An existing career reserves earlier draws when its first picker appears. No earlier prizes
   are granted. A newly installed car can enter a future draw. An observed offer keeps its order
   and size on reload. The game still awards the chosen car and handles the save.

Game Type applies to the whole installation. Each existing career asks for confirmation when
switching in or out, including with `--skip-launcher`. Cancel to leave the profile alone.
Standard uses its normal choices even for an unpaid prize. Returning to Randomiser preserves
the original seed and reservations.

## Backups and recovery

Close the game before copying a profile. Keep `profile.toml` and the entire `user` folder.
The file `user/<XUID>/randomiser.v1` contains the seed, version, offers, reservations and
selection status. To restore a launcher backup, extract the complete ZIP and use **Profile →
Import Save**. Keep `randomiser.backup` with the selected save. The launcher checks the history
and both main save files against that snapshot. A mismatch requires the matching backup.

The prototype records acceptance separately from ownership. If a save was lost and the game
reopens the picker, you can choose again from the same list. Check **My Cars** after a crash.
The prototype cannot independently confirm a completed grant or repair a partial save.
It conservatively requires content for every previously displayed offer, including accepted
offers. If a model is missing, restore its content before playing.

## Test coverage

Private Windows tests covered stock 1.0 and Rev 1 USA and PFP4 Vanilla on 1.0.
The observer has been verified on career entry and, in the earlier diagnostic, after an Event List
race. World Tour finishes, every starter and reward, and Linux and macOS play still need validation.
The launcher uses the system SQLite 3 library for its private database. It leaves the shared
database and cached mode variants in place.
