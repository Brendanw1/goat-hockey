# §32 and §33 — PRE-REGISTERED 2026-12-24, before any rate is computed: passing and the power play in the rankings

Question from Brendan: Draisaitl (72nd) and Crosby (57th among centers in 2026-27) look too
low. The ranking counts own shots at equal strength only. Does adding passing, then the
power play, make a better ranking, or only a more agreeable one? **Where those two land is
reported and decides nothing.**

## What the data can and cannot say
The league names the passer on goals only. There is no public record of a pass before a
saved shot. So passing is estimated, not counted.

## §32 Passing at equal strength
Regular season, same shots, minutes and exclusions as `/rankings` (§31).
- `T`: expected goals of his teammates' shots on goal while he is on the ice. `TG`: their goals.
- `A1`, `A2`: his first and second assists on those goals.
- `share = (A1 + w*A2 + k*m) / (TG + k)`, `m` the mean of `(A1 + w*A2) / TG` at his position (C, L, R, D).
- `xA = share * T * c`, `c` by position so that total `xA` equals total `A1`.
- `created per 60 = (own xG + xA) / equal-strength minutes * 60`. One unit is one expected
  goal from his shot or his first pass. No other weights.

`k` (25, 50, 100, 200, 400 goals) and `w` (0, 0.25, 0.5, 1) are chosen once, on season pairs
with the later season 2011-12 to 2023-24, by correlation with the next season's A1 per 60 inside
position. `w = 0` stays unless another gains 0.005 or more.

**Test pairs, not used for any choice:** 2024-25 to 2025-26, and 2025-26 to 2026-27 (through
2026-12-22). Players with 500 minutes in the first season and 250 in the second. Correlations
are inside position (position and pair means removed), pooled, 95% interval from 2,000
resamples of players.

| Gate | Test | Pass |
|---|---|---|
| P1 counts | first plus second assists, all strengths, from play-by-play against box scores, 2025-26 and 2026-27 | equal for 99.5% of player-seasons |
| P2 on ice | scorer and first passer are in the on-ice list for the goal | 98% of equal-strength goals |
| P3 estimate | `xA` per 60 against raw `A1` per 60, predicting next A1 per 60 | gain above 0, lower bound above -0.02 |
| P4 ranking | created per 60 against own xG per 60, predicting next goals plus first assists per 60 | lower bound of the gain above 0 |
| P5 fair judge | the same two, predicting his team's next equal-strength goals per 60 with him on the ice minus without him | lower bound of the gain above -0.02 |

P4 leans toward passing because first assists are in its target. P5 does not: it asks only
whether his team scores. "Better" needs P5's lower bound above 0. If P1 or P2 fails nothing
ships. If P3 fails, raw `A1` per 60 is shown as a column and is not in the ranking. If P4 or P5
fails, passing is a column and the ranking stays on own shots.

## §33 Power play
Own state, own minutes, own shot model. Power play: his team has more skaters and the other
side has four or fewer. A pulled goalie at 6-on-5 is not a power play.
- **Shot model.** T: LightGBM (200 trees, 15 leaves, rate 0.05, 200 per leaf) on distance, angle, shot
  type, previous event and gap, rebound, flurry, puck travel, time into the shift, and manpower
  (5v4, 5v3, 4v3, other). S: logistic on distance, angle and shot type. Trained 2010-11 to
  2023-24, isotonic on 2024-25. T is used only if its raw log loss on 2024-25 is lower by 0.0003.
- `xA` as in §32 with its own `k` and `w`. Rates are pulled toward the position mean by `h`
  minutes (50, 100, 200, 400), chosen on the same earlier pairs against next goals plus first
  assists per 60 of power play.
- **Total offense per 82 games** = equal-strength part + power-play part. Each part is (his rate minus
  the minute-weighted mean rate at his position in that state) * his minutes per game in that state
  / 60 * 82. Ice time on the power play is not a bonus by itself; doing better with it is.

| Gate | Test | Pass |
|---|---|---|
| V1 shot model | 2026-27, never seen: AUC; beats the logistic S or equals it; total xG against goals | AUC >= 0.62; log loss not above S by 0.001; within 10% |
| V2 minutes | power-play time per player-game against the league's Event Summary, 60 random games, 30 a season | 95% within 10 seconds, total within 1% |
| V3 goals | power-play goals per player against box scores, both seasons | equal for 99% |
| V4 rate | power-play created per 60, predicting next goals plus first assists per 60 of power play; 100 minutes, then 50 | r inside position above 0, lower bound above 0, and not below the raw rate by more than 0.02 |
| V5 total | total offense per 82 against its equal-strength part alone, predicting next goals plus first assists per game, both states | lower bound of the gain above 0 |

Ship the power-play column if V1-V4 pass and the total if V5 passes too.

## Reported, not gated
Both players step by step; movement by position and under 25; how far a rank can move by chance
(games resampled); first half against second half of 2025-26, because this season's list rests
on half a season; finishing left out (goals minus xG); A1 per goal by rink, home against road.

Seen before writing: event counts, on-ice coverage, the current ranking rows of the two
players, and the 2026-27 own-xG correlations of §31. No assist rate for any player has been computed.
