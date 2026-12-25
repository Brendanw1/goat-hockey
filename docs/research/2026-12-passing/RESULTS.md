# Passing and the power play in the rankings: §32 to §35, results

2026-12-24. Tests: 2024-25 to 2025-26 and 2025-26 to 2026-27 (through December 22), 1,012 player
pairs, 602 players. Registrations: [§32 and §33](REGISTRATION-32-33.md), [§34](REGISTRATION-34.md), [§35](REGISTRATION-35.md).
Every player: [rankings-to-check.csv](rankings-to-check.csv). **Nothing here is on the site.**

## Answer
Passing makes the ranking better. Even-strength own xG plus expected first assists beats own xG alone at
predicting next goals plus first assists (r 0.52 against 0.40) and at predicting how much more his team
scores with him on the ice (0.47 against 0.35). The second test does not reward passers by design.

By the rules set first, it does not ship: two source-count checks missed their marks. That is for Brendan to rule on.

## The two players, rank among centers
| | Today | With passing | With passing and power play |
|---|---|---|---|
| Draisaitl 2026-27 | 72 | 34 (likely 20 to 74) | 15 (7 to 44) |
| Draisaitl 2025-26 | 120 | 22 (12 to 59) | 7 (4 to 27) |
| Crosby 2026-27 | 57 | 45 (19 to 89) | 57 (23 to 107) |
| Crosby 2025-26 | 114 | 46 (27 to 81) | 31 (16 to 60) |

- **Draisaitl** is still held down by finishing, which no version counts: this season 15 even-strength goals on 8.1
  xG and 13 power-play goals on 8.9. With him on, his side has 48 even-strength goals on 31.0 xG. That is
  luck, or shots made better by passes the shot model cannot see. These data cannot separate them.
- **Crosby** falls back with the power play: 3 goals and 2 first assists in 120 minutes.

## Marks
First run failed P1, P2, V3, M1 and M4. §35 allowed one repair and one more run. Final:

| Gate | Result | Mark | |
|---|---|---|---|
| P1 assists equal box scores | 99.1% of 1,773 player-seasons | 99.5% | **FAIL** |
| P2 scorer and passer on the ice list | 98.7% | 98% | PASS |
| P3 estimate against raw first assists | +0.067 (0.027 to 0.106) | above 0 | PASS |
| P4 next goals plus first assists | +0.118 (0.085 to 0.150) | above 0 | PASS |
| P5 team goals with him on minus off | +0.120 (0.085 to 0.153) | above -0.02 | PASS, better |
| M1 passer model | loss 0.461 against 0.528; slope 0.96; defensemen -7.0% | see §34 | PASS on the second look |
| M2 passer model against flat share, next first assists | +0.030 (0.007 to 0.053) | above 0 | PASS |
| M5 the same, team goals | -0.010 (-0.022 to 0.002) | above -0.02 | **FAIL** |
| M4 passer model, power play | -0.062 (-0.115 to -0.013) | above 0 | **FAIL** |
| V1 power-play shot model, 4,925 shots of 2026-27 | AUC 0.655; total +0.3% | 0.62; 10% | PASS |
| V2 power-play minutes, 60 games | 99.3% within 10 s; total +0.2% | 95%; 1% | PASS |
| V3 power-play goals equal box scores | 98.98% of players | 99% | **FAIL** |
| V4 power-play rate | r 0.38 (0.26 to 0.49) | above 0 | PASS |
| V5 total against even strength alone | +0.015 (0.006 to 0.023) | above 0 | PASS |

## The failures
- **P1:** 16 player-games, all 2026-27. The league changed the assists on 9 goals after the play-by-play was pulled. Its game
  log agrees with the box scores in all 16. Refetching the 10 affected games brings the mismatches to 0. Draisaitl
  and Crosby stay 34th and 45th. Largest move: 11 places. Two scorers changed too, so the live
  site has the old scorer on those two shots.
- **V3:** 18 player-games. The play-by-play has the wrong skater count at the second of the goal. 2,373 goals against 2,379.
- **M5, M4:** the passer model names the right passer more often than position alone (48% against 35%) and predicts first
  assists better, but the ranking is no better with it. The flat share stays. The model is kept in `staged/`, unused.
- Also found: `box_player_game.parquet` has 0 assists for every goalie. Not fixed.

## Limits
- Passes before saves are not public. These are expected first assists, not passes.
- Plain goals plus first assists per 60 is close behind: 0.49 against 0.52 for next points and 0.46 against 0.47 for team goals. Neither
  gap is clear of zero. The gain is over today's ranking, not over counting points.
- Points per game alone predicts next points per game better than the total (0.79 against 0.66), mostly because
  ice time repeats. The total is a rating per opportunity, not a points forecast.
- Half a season is thin. The typical center could move about 75 places by chance (80% range); it was 79 before.
- Rinks do not look like a problem: first assists per goal vary by 1.2 points between rinks, against 0.9 expected by chance.
- Expected first assists follow a player to a new club, but less well: r 0.29 for movers, 0.43 for the rest.
- The rate still carries teammates' shots.

## 2026-27, top ten by position
### Centers
| Player | Age | Today | With passing | Likely range | With power play |
|---|---|---|---|---|---|
| Jack Hughes | 25 | 4 | 1 | 1 to 13 | 1 |
| Logan Stankoven | 23 | 5 | 2 | 1 to 21 | 4 |
| Macklin Celebrini | 20 | 16 | 3 | 1 to 20 | 2 |
| Nathan MacKinnon | 31 | 27 | 4 | 1 to 28 | 3 |
| Sebastian Aho | 29 | 35 | 5 | 1 to 30 | 5 |
| Mason McTavish | 24 | 1 | 6 | 3 to 34 | 11 |
| Boone Jenner | 33 | 2 | 7 | 2 to 40 | 12 |
| Tage Thompson | 29 | 7 | 8 | 5 to 33 | 7 |
| Jiri Kulich | 22 | 3 | 9 | 4 to 45 | 13 |
| Jake Guentzel | 32 | 18 | 10 | 5 to 44 | 8 |

### Left wings
| Player | Age | Today | With passing | Likely range | With power play |
|---|---|---|---|---|---|
| Brandon Hagel | 28 | 1 | 1 | 1 to 3 | 1 |
| Taylor Hall | 35 | 2 | 2 | 1 to 4 | 2 |
| William Carrier | 32 | 3 | 3 | 2 to 12 | 3 |
| Zach Benson | 21 | 19 | 4 | 4 to 16 | 6 |
| Kyle Connor | 30 | 5 | 5 | 5 to 19 | 4 |
| Joel Farabee | 26 | 6 | 6 | 4 to 20 | 8 |
| Matthew Tkachuk | 29 | 20 | 7 | 3 to 25 | 7 |
| Trevor Connelly | 20 | 14 | 8 | 4 to 21 | 11 |
| Brady Tkachuk | 27 | 4 | 9 | 4 to 27 | 5 |
| Anders Lee | 36 | 13 | 10 | 4 to 26 | 12 |

### Right wings
| Player | Age | Today | With passing | Likely range | With power play |
|---|---|---|---|---|---|
| Jackson Blake | 23 | 3 | 1 | 1 to 9 | 1 |
| Timo Meier | 30 | 1 | 2 | 2 to 10 | 2 |
| David Pastrnak | 30 | 7 | 3 | 1 to 14 | 3 |
| Seth Jarvis | 25 | 26 | 4 | 1 to 35 | 7 |
| Adrian Kempe | 30 | 6 | 5 | 4 to 30 | 4 |
| Mikko Rantanen | 30 | 39 | 6 | 4 to 30 | 6 |
| Pavel Dorofeyev | 26 | 2 | 7 | 3 to 36 | 8 |
| Andrei Svechnikov | 26 | 19 | 8 | 3 to 43 | 10 |
| Alex Tuch | 30 | 17 | 9 | 4 to 34 | 12 |
| Arseny Gritsyuk | 25 | 16 | 10 | 5 to 31 | 11 |

### Defensemen
| Player | Age | Today | With passing | Likely range | With power play |
|---|---|---|---|---|---|
| Cale Makar | 28 | 5 | 1 | 1 to 4 | 1 |
| Cole Hutson | 20 | 1 | 2 | 1 to 4 | 3 |
| John Carlson | 37 | 2 | 3 | 1 to 11 | 5 |
| Matthew Schaefer | 19 | 3 | 4 | 2 to 8 | 2 |
| Rasmus Dahlin | 26 | 9 | 5 | 3 to 25 | 4 |
| Zach Werenski | 29 | 7 | 6 | 5 to 30 | 8 |
| Lane Hutson | 22 | 51 | 7 | 5 to 27 | 7 |
| Roman Josi | 36 | 6 | 8 | 5 to 28 | 9 |
| Justin Barron | 25 | 13 | 9 | 5 to 33 | 12 |
| Jakob Chychrun | 28 | 4 | 10 | 5 to 39 | 11 |

## 2026-27, under 25, rank inside position
| Player | Age | Today | With passing | Likely range | With power play |
|---|---|---|---|---|---|
| Jackson Blake (R) | 23 | 3 | 1 | 1 to 9 | 1 |
| Logan Stankoven (C) | 23 | 5 | 2 | 1 to 21 | 4 |
| Cole Hutson (D) | 20 | 1 | 2 | 1 to 4 | 3 |
| Macklin Celebrini (C) | 20 | 16 | 3 | 1 to 20 | 2 |
| Matthew Schaefer (D) | 19 | 3 | 4 | 2 to 8 | 2 |
| Zach Benson (L) | 21 | 19 | 4 | 4 to 16 | 6 |
| Mason McTavish (C) | 24 | 1 | 6 | 3 to 34 | 11 |
| Lane Hutson (D) | 22 | 51 | 7 | 5 to 27 | 7 |
| Trevor Connelly (L) | 20 | 14 | 8 | 4 to 21 | 11 |
| Jiri Kulich (C) | 22 | 3 | 9 | 4 to 45 | 13 |
| Cole Knuble (R) | 22 | 15 | 12 | 3 to 46 | 17 |
| Oliver Kapanen (C) | 23 | 11 | 12 | 4 to 62 | 27 |
