# §27 — PRE-REGISTERED (2026-12-24, before any run): a rush input that finds rushes

## What is wrong now
`rush_v2` marks a shot only when the same team logged a takeaway or a won draw
in its own or the neutral zone within 4 seconds, with nothing else in between.
It marks 0.5% to 1.1% of shots a season (0.46% in 2025-26). Hand tracking puts
47.8% of 2021-22 five-on-five goals off the rush (Corey S., All Three Zones,
"What A Rush", 2024-10-04). Correction to REGISTRATION-26: the scan does read
every event; it is the definition that is too narrow. `prev_event` and
`time_since_prev` are the inputs that see only shots.

Already seen before writing this: the rates above, and the §25 refit result
(AUC 0.7322 against the live 0.7482 on 2025-26). The 2025-26 season has been
used as a test set before, so a small win on it is weak evidence.

## New definition
For an attempt by team T, take the most recent earlier event in the same period
whose location is outside T's offensive zone (at or behind the far blue line).
- `out_gap`: seconds from that event to the attempt. It is an upper limit on how
  long the puck has been in the zone.
- `origin`: that event's zone, defensive or neutral, from T's side.
- `how`: turnover (T takeaway or opponent giveaway), opponent attempt (their
  shot, miss or blocked shot), draw, or other. Read from that event.
- A stoppage, or a draw in T's offensive zone, after that event cancels it.
- `rush` = `out_gap` <= W and `how` is not a draw.

The feed cannot show: forecheck pressure on an exit, regroup against reload,
carry against dump, or passes. Those of the article's types are not claimed.

## Gates
Data: corrected play-by-play, 2010-11 to 2025-26.
- **R1, size and origin.** W is picked from {4, 5, 6, 7, 8, 10, 12, 15} as the
  one whose share of 2021-22 five-on-five goals is nearest 47.8%. That share is
  then fitted, not evidence. Evidence is two figures not used to pick W:
  defensive-zone origin within 10 points of 65% of rush goals, and turnovers
  within 10 points of 51% of neutral-zone rush goals. Both needed.
- **R2, against hand tags.** Ten Big Data Cup games, thinned to the league
  feed's event mix as in §26 (50 draws, seed 27). True rush attempt: within 6
  seconds after the same team's tagged entry. Gate at the W from R1: precision
  >= 0.60 and recall >= 0.60. Also reported at 4 and 8 seconds.
- **R3, does it carry information.** LightGBM with the §12 settings (600 trees, no
  early stopping), trained on 2010-24, isotonic calibration on 2024-25, tested
  once on 2025-26. No fallback to the logistic model: that rule, missed by a
  hair, is why the §25 refit scored 0.7322 (its trees had the better 2024-25 AUC,
  0.7587 against 0.7463).
  A = §12 inputs. B = A with `rush_v2` replaced by rush, out_gap, origin, how.
  C = B plus the type, side and age of the last event of any kind. The better of
  B and C on 2024-25 log loss goes forward. Gate: its AUC minus A's has a 95%
  interval above zero, resampling games (1,000 draws).
- **R4, publish as the live xG.** AUC >= 0.7482, Brier <= 0.08197, calibration
  slope 0.90-1.10 and season total within 5% on the same 60,788 attempts, and
  R3 passes. Otherwise live xG stays.
- **R5, the site's rush/60 column.** Uses the new definition if R1 and R2 pass.
  If either fails, the column comes off the site; today's version is not kept.

Leak check before R3 is read: `out_gap` and the last-event age must not have a
different share of zero-second or missing values for goals than for saves by
more than 5 points. If they do, stop and fix.

## Entry rulings (Brendan, 2026-12-24), described, no gate
1. A dump-in the other team's goalie plays is a failed entry; also counted as
   "neither".
2. Carried in and dumped in the same second is a carry; also counted under a
   "both" label.
Report how many of the 1,482 tagged entries each touches, and what it does to
entry totals, the carried share, and the rate of shots within 15 seconds.
