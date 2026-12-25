# §35 — PRE-REGISTERED 2026-12-24, after the first run of §32-§34 and before the second

First run (`staged/2026-12-passing/out/gates_first.json`): **P1 FAIL** (96.1% of player-seasons),
**P2 FAIL** (97.7%), **V3 FAIL** (89.7%), **M1 FAIL** (slope 1.106; defensemen 13.3% short), **M4
FAIL**. P3, P4, P5, M2, V1, V2, V4, V5 passed. By rule nothing ships from that run.
The two players' rows have still not been looked at.

## What was wrong
- P1: the misses are goalies. `box_player_game.parquet` stores 0 assists for every goalie; the league's
  own totals agree with the play-by-play in 12 of 12 looked up. The box table is wrong, not the passes.
- P2: 392 equal-strength shots of 2025-26, mostly overtime, have no on-ice list.
- V3: the counter let shootout goals in. They were never in any rate.
- M1: a real fault. The model is too timid and gives defensemen too few passes.

## Repairs
1. P1 counts skaters. V3 leaves out shootouts and penalty shots.
2. Empty on-ice lists are filled from the shift charts (skaters whose shift covers the second of the shot,
   start excluded, end included), in all seasons.
3. Passer model, same trees and inputs, plus one recalibration fitted on 2024-25 goals only: logistic on the
   log-odds of its chance with an offset for each position. No 2025-26 or 2026-27 goal is used.

## Gates
All marks of §32-§34 stay as written and are read again on repaired data. One is added:
**M5**: created per 60 with the passer model against the §32 version, predicting on-minus-off team goals:
lower bound above -0.02. The passer model is used at equal strength only if M1, M2 and M5 pass.

This is a second look at the same test seasons, so M1 is weaker evidence than a first look. There is no
third: if M1 or M4 fails again, §32 is used in that state.
