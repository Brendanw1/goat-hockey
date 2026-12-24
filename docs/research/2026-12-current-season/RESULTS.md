# §30 results: standings and team stats from the league's own files (2026-12-24)

Registered in `REGISTRATION-30.md`, committed as `4fd4461` before any rebuild. Code and output:
`staged/2026-12-current-season/`. Plain-language write-up: `docs/research/2026-12-before-after/`.

| Gate | Found | Result |
|---|---|---|
| N1 rebuild 2025-26 | 0 of 288 cells wrong | PASS |
| N2 2026-27 against the league table | 0 of 288 cells wrong | PASS |
| N3 last ten and streak | 0 of 32 teams wrong | PASS |
| N4 goals by period, 2025-26 | 0 of 96 cells wrong; shots differ in 25 cells (reported only) | PASS |
| N5 leaders | goals, assists and points equal | PASS |
| N6 dates | present on every current-season page (checked by reading them) | PASS |

600 games through 2026-12-22; the site had 325 through 2026-11-14.

## What differs from the plan
- Goals by period come from the league's per-game stats, not from goal events.
- The game-winning-goals board is gone, because box scores do not list them.
- Links to single games that used BDL ids no longer open. Games now carry league ids.

## Other faults fixed on the way
Overtime losses counted twice in home and road splits; streaks ignored overtime; goals per game
by season doubled the home goals; rest days included the summer (Edmonton 9.4, now 2.2); Utah
listed twice on the Periods page; ties in the table were in no set order.

## What keeps it current
`refresh_daily.sh` now runs `pull_game_stats.py` and `build_stats.py`. The nightly league pull
is skipped while the EDGE pull is running. The rankings do not advance each night.
