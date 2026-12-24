# Player pages, name matching and links (2026-12-24)

Code, checks and backups: `staged/2026-12-player-pages/`. Published the same day.

## Cause
Pages were joined to league data by name. Accents, nicknames and shared names broke
the join, and some players were missing from the source list altogether. Both
Elias Petterssons carried the two players' minutes added together.

## Now
Every page row carries the league id (`nhl_pid`). Skaters match on surname plus birth
date within a day; goalies on name; the two Matt Murrays are set by hand. A player
the source list lacks uses his league id as his page id.

| | Before | After |
|---|---|---|
| Player pages | 869 | 1,122 |
| 2025-26 players with ice time and no page | 259 skaters, plus goalies | 0 of 1,038 |
| 2025-26 box-score names that link | 728 of 925 | 925 of 925 |
| 2026-27 box-score names that link | 756 of 815 | 815 of 815 |
| RAPM rows that link | 544 | 659 |
| Leaderboard links to a missing page | 52 | 0 |

Skater minutes are within 1% of the official box score for everyone.

## Other faults found and fixed
- Goals were counted as shifts.
- Second-overtime playoff minutes were dropped as if they were a shootout.
- The shift file for game 2025020565 (BUF at NJD) also holds a VGK-SJS game. It
  inflated 37 Vegas and San Jose pairs, by about 13 minutes for Celebrini and Smith.
- About 60 games list every shift twice. Pair minutes and RAPM were not affected.

## Still open
- The skating (EDGE) block showed one player's numbers on every page. It is off
  until ZCode's pull finishes, then `build_players.py` puts it back.
- Newly added players have no style group. The grouping used the bad rush column and
  needs its own registered rerun.
- 25 added players have no height, weight or birthplace.
- Players from older seasons with no page stay unlinked.
