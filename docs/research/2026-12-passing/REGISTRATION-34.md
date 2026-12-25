# §34 — PRE-REGISTERED 2026-12-24, before any passing number is computed: a passer model

Asked for by Brendan after §32 and §33 were committed: "a more deliberate passing model". §32
gives a player one flat share of what his teammates create. This model looks at each shot and
asks who would have passed it. §32 becomes the benchmark it has to beat.

## Why this works without passes on saved shots
The league names the passer on goals only. For a teammate's shot `s`:

    P(goal and i made the last pass) = P(goal | s) * P(i made the last pass | s, goal)

The first term is the shot model. The second can be learned from goals alone, because it is
conditioned on a goal. Their product, summed over teammates' shots, is a player's **expected first
assists**. Nothing has to be assumed about passes before saves. What it cannot do is count
passes, or value a pass that led to no shot.

## The model
One row per skater on the ice with the shooter, for each goal. Target: he has the first assist.
LightGBM (300 trees, 15 leaves, rate 0.05, 200 per leaf, L2 = 1). Inputs, none of them a name:
- the shot: distance, angle, side, type, rebound, flurry, time since the last event, puck travel, rush;
- the event before it, of any kind: type, gap in seconds, own side or not, whether this skater or the shooter made it;
- both players: position (C, L, R, D), where each usually shoots from that season (mean distance and side),
  own shots per game, seconds into the shift for the shooter;
- the gap between this skater's usual side and the side of the shot; manpower.

Equal strength and power play are fitted separately (150 trees, 7 leaves, 100 per leaf for the power play).
Training goals: 2010-11 to 2023-24. For choosing `k`, those seasons are scored by a model fitted on the
other half of them (odd against even).

**Skill.** `base_i` is the sum of the model's chances over goals he was on for and did not score.
`skill_i = (A1 + w*A2*r + k) / (base_i + k)`, `r` the league ratio of first to second assists.
`xA_i = skill_i * sum of xG * chance` over teammates' shots. `k` (2, 5, 10, 20, 40, 80 expected assists) and `w`
(0, 0.25, 0.5; 0 unless another gains 0.005) chosen as in §32, on the same earlier pairs. Only the
season being ranked is used: this is a rating of that season, not a career.

## Gates (same players, pairs, floors and intervals as §32)
| Gate | Test | Pass |
|---|---|---|
| M1 passer | equal-strength goals of 2025-26 and 2026-27, never seen: log loss against a flat share by position | lower, interval clear of 0; slope 0.9 to 1.1; expected passes within 5% of actual, and within 10% for each position |
| M2 value | `xA` per 60 against the §32 `xA` per 60, predicting next first assists per 60 | gain above 0 and lower bound above -0.01 |
| M3 ranking | own xG plus this `xA` against own xG alone: the P4 and P5 tests | both pass as in §32 |
| M4 power play | M1 and M2 on power-play goals and rates, floors of §33 | as M1 (within 10%, each position 15%), as M2 |

If M1 and M2 pass, this `xA` replaces the §32 `xA` everywhere at equal strength, and P3-P5, V5 are read with
it. If M2 fails, the simpler §32 estimate is used and this model is reported as not worth its size.
M4 decides the same for the power play.

## Reported, not gated
Which inputs matter; the chain for Draisaitl and Crosby (teammates' shots, chance per shot, skill);
players who changed teams, where the estimate must follow the player; a version carrying the previous
season's skill forward.

## Data rule added now, for §32 and §33 as well
57 of 1,312 games of 2024-25 and one of 2013-14 have no shift charts. Shots and goals from games without
minutes are left out on both sides of every rate.

Seen before writing: the shot and goal counts by season, on-ice coverage, and that the minutes equal the
published ones. No assist rate has been computed.
