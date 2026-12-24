# §24 (draft) — PRE-REGISTERED 2026-12-24, before any run: stint RAPM and inferred blue-line crossings

Drafted here because ZCode has §18-§23 reserved. Not yet in the ledger.

## What was already seen
A probe on 2023-24 to 2025-26 was run on 2026-12-23. Those three seasons are
therefore NOT evidence for the gates below. The gates are judged on windows
nobody has fitted with this design:

- U1 = 2010-12, U2 = 2013-15, U3 = 2016-18, U4 = 2019-21 (start years).
- The season after each window (2013, 2016, 2019, 2022) is the forward test.

## Part A — stint RAPM

**Data.** Regular season, periods 1-3, 5v5 with both goalies in. A stint is a
stretch with no change of skaters, goalies, period or score.

**Rows.** Two per stint, one per attacking team. Weight = hours.

**Columns.** 5 attackers, 5 defenders, the defending goalie, home, score state
(-2,-1,+1,+2 or more; tied is the reference), period 2 and 3, share of the
stint within 15 s after a faceoff in the attacker's offensive, defensive or
neutral zone, season.

**Responses.** (X) expected goals per hour on all unblocked shots: fastRhockey
xG, scaled per season so 5v5 xG equals 5v5 goals. (S) goals minus expected
goals per hour: this is where goaltending and finishing live.

**Penalties.** Separate ridge penalties for skaters and goalies, chosen by
5-fold CV with whole games held out.

**Comparator.** The production `design()` from `build_rapm_v7.py`, pooled, with
`xg_v1` and lambda 1000, imported and run on the same window and the same game
halves. Not a copy.

| Gate | Test | Pass |
|---|---|---|
| S0 build | simulated coefficients recovered; 5v5 minutes vs MoneyPuck 2025-26 | r >= 0.95; r >= 0.99 |
| S1 defense repeats | split-half of the defensive rating, defensemen >= 400 min per half | beats production in 4 of 4 windows, mean >= 0.40 |
| S2 offense repeats | split-half of the offensive rating, all skaters >= 400 min per half | >= 0.55 in at least 3 of 4 |
| S3 isolates the player | skaters whose main team changed between the window's last season and the next season (>= 800 min in window, >= 400 next): correlation of the net rating with next-season on-ice net xG/60, against the same for raw on-ice net xG/60 | mean difference over 4 windows > 0 |
| S4 goalie terms earn their place | CV error with and without goalie columns | lower for S in at least 3 of 4; for X, reported only |
| S5 face validity | career fit 2010-2025, offense, forwards >= 100 games | McDavid <= 8, at least 2 of the 8 registered names in the top 10 |

Recommendation to replace the live RAPM only if S0-S5 all pass.

## Part B — blue-line crossings, for and against

The NHL feed does not record entries or exits. The puck's zone is known at each
located event, so a change of zone between two events in the same stretch of
play implies a crossing (McCurdy 2024, hockeyviz.com/txt/bluelineTraversals).
Crossing time is set to the midpoint of the gap. Controlled entries and dump-ins
cannot be told apart.

Four ratings per skater, same design as Part A: exit offense, entry offense,
exit defense, entry defense. Exposure is time with the puck in the zone the
crossing starts from.

| Gate | Test | Pass |
|---|---|---|
| E1 zone time is right | inferred 5v5 on-ice offensive-zone share vs NHL EDGE even-strength share, 2024-25, >= 400 min | r >= 0.70 |
| E2 entries are right | Big Data Cup 2026 (10 NHL games, hand-tagged): thin the tagged events to NHL feed density, infer entries, compare counts per team-game | mean r >= 0.60 over 200 thinnings |
| E3 ratings repeat | split-half of each rating, U1-U4, skaters >= 400 min per half | mean >= 0.40 for each |

If E1 or E2 fails, crossings are not published as entries.

## Part C — pair_toi() period fix
Not a model. Pass = corrected shared minutes match an independent per-second
count for every pair on the board.

---

## Amendment 1 — 2026-12-24, still before any fit

Two data faults were found while building stints and the pair board. No RAPM or
crossing model had been fitted.

1. **Season files.** `play_by_play_2014..2018.parquet` each hold the FOLLOWING
   season (2014-15 .. 2018-19). 2013-14 play-by-play is not on disk, and 2018-19
   is on disk twice. Stints now pick the file by the game ids inside it.
   Windows become U1 = 2010-12, U2 = 2014-16, U3 = 2017-19, U4 = 2020-22;
   forward-test seasons 2014 (two years on, since 2013 is missing), 2017, 2020,
   2023. Career fit = 2010-2025 without 2013.
2. **Pair minutes.** The period fix alone fails Part C. Shared minutes also
   (a) count duplicated shift rows twice and (b) include games with no xG in
   the numerator (52 regular-season, 82 playoff). The script's own docstring
   specifies even-strength time, while the code used all situations. The patch
   covers all four; the gate is unchanged (match a per-second count).

Clarifications: "production" comparator rows are matched by game id, so 2018-19
counts once. S5 ranks offense per 60. The S0 simulation uses low noise, because
it tests the code and not the precision of the ratings.
