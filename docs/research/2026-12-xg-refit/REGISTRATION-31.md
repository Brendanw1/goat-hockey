# §31 — PRE-REGISTERED 2026-12-24, before any fit: repairing GOAT xG and its player rates

## Faults found by reading the code and the 2010-26 table
1. **Wrong seasons.** Five season files held the following season and 2013-14 was absent.
   Every model fitted before 2026-12-24 learned from that table.
2. **Wrong goalie.** `empty_net` tests whether the SHOOTER'S goalie has been pulled. It
   flags 319 shots, none at an empty net (8.8% scored). The 168 shots at a truly
   empty net, all goals, are treated as ordinary shots.
3. **Dead inputs.** Only equal-strength shots are used, so `is_pp`, `is_sh` and
   `strength` never vary. `rush_v2` finds about 1% of real rushes (§29).
4. **Wrong minutes.** The site divides equal-strength xG by ALL minutes, power play and
   penalty kill included. That lowers the rate of anyone who plays special teams.
5. **A rule, not the data, sank the last refit.** §25's selection rule fell back to a
   logistic model (AUC 0.7322). The tree model on the same corrected data had 0.7471.

## Models (LightGBM, §12 settings, no tuning)
Train 2010-11 to 2023-24, calibrate on 2024-25 (isotonic), as the live model does.
- **L**: the live model, frozen, with its own inputs as the live site builds them.
- **A**: corrected seasons, same inputs. Isolates fault 1.
- **B**: A, without shots at an empty net and without `empty_net`, `is_pp`, `is_sh`,
  `strength`, `rush_v2`. Fixes 1-3.

Choice, on 2024-25 raw predictions over shots at a goalie: B unless its log loss is more
than 0.0003 above A's. No other candidate.

## The test, once
**2026-27, all 600 games through 2026-12-22.** No version of this model has seen it.
Equal-strength shots on goal at a goalie. 2025-26 is reported again but has been used
before, so it decides nothing.

| Gate | Test | Pass |
|---|---|---|
| Y1 sound alone | AUC, calibration slope, total xG against goals | >= 0.70; 0.9-1.1; within 5% |
| Y2 not worse than live | AUC difference and log loss difference, 95% interval, games resampled 2,000 times | lower AUC bound above -0.003; upper log loss bound below +0.0010 |
| Y3 minutes | total time from shifts against box-score time, players with 200+ minutes, both seasons | within 1% for 99% of players |
| Y4 five-on-five part | 2025-26 minutes from the same counter against the §24 stints | r >= 0.999 and median gap under 0.5% |

Ship the chosen model if Y1 and Y2 pass. Ship the new per-60 rates if Y3 and Y4 pass;
that is a correction of arithmetic and does not depend on the model. A pass on Y2 says
"right and not worse", not "better". It is called better only if the AUC interval is
wholly above zero.

## Reported, not gated
- xG against goals, AUC, by position (C, LW, RW, D) and for players under 25, live and new.
- Rank moves by position. Which part comes from the model and which from the minutes.
- Whether 2025-26 rates track 2026-27 goals per 60, old and new rate.
- Goalies: goals saved against expected, equal strength.

Age is age on 31 January of the season. Floors for a ranking: 500 equal-strength minutes in
2025-26, 250 in 2026-27; goalies 500 and 200 shots faced.

Seen before writing: event counts for 2026-27 and the league's leaders page. No 2026-27
shot has been scored by any model.
