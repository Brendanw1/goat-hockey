# §29 — PRE-REGISTERED (2026-12-24, before any goal is read): rush goals from the NHL's goal tracking

§27 failed because the league's event log does not record recoveries, passes or
entries. The league also publishes puck and player positions, 10 a second, for the
12 to 14 seconds before each goal. This tests whether those clips can say how the
puck got in, for goals only.

## Data
- Clips: Kervin, "NHL Goal Event Tracking Data", doi 10.5281/zenodo.21608977,
  2023-24 to 2025-26. A published copy, so nothing is pulled from the league.
- Hand tags: Big Data Cup 2026, ten games, 1,482 tagged entries with tracking of
  their own (30 a second, from broadcast video, with gaps). Non-profit research use.
- Already seen: two clips looked at by hand, the published shares below, and all
  earlier results in this ledger.

## Reader
Rotate so the scoring team attacks +x. Goal instant: first frame of the final run
where the puck is at rest or in the net. Release: the scorer's last approach
within 12 ft of the puck before that. Entry: the last time before the release the
puck goes from x < 25 to x >= 25. No crossing in the clip means no entry.
- `controlled` or `dumped`: a logistic model on how close the nearest attacker is to
  the puck around the crossing, the share of the next 1.5 s an attacker is within
  6 ft, puck speed after the crossing, and how deep the puck goes. Trained on the
  hand tags of the first five Big Data Cup games by date, tested on the last five.
- `rush`: a controlled entry with the release within 6 seconds. Six is the limit
  Edgehalla used on the same clips; 4, 5, 7, 8 and 10 are reported, not chosen from.
- `origin`: defensive zone if the puck was at x < -25 in the clip before the entry,
  otherwise neutral.

Five-on-five, both goalies in, regular season, periods 1-3 for team work.

## Gates
| Gate | Test | Pass |
|---|---|---|
| G1 clips agree with the event log | the scorer's position at release against the logged shot location; share of goals usable | median gap <= 4 ft, usable >= 97% |
| G2 finds entries | tagged entries where the puck is tracked for most of the 2 s either side: a crossing the same way within 2 s | >= 85% found |
| G3 tells carried from dumped | controlled (carried or passed) against dumped, last five games | balanced accuracy >= 0.80 |
| G4 size | five-on-five share of goals that are rushes, against about 35% on the same clips (Edgehalla, 2026-10-29) | within 5 points |
| G5 outside check | team rush counts 2025-26 against Glin (2026-05-04), who used a different rule on the same clips | r >= 0.70 |
| G6 team habit | team rush share, odd against even games, 96 team-seasons | r >= 0.40, else it does not join the fingerprints |

Reported, no gate: defensive-zone origin against All Three Zones' 65%, the share by
hand (47.8% in 2021-22), how many of these rushes the §27 and `rush_v2` rules find,
and rush goals by player.

If G1-G3 pass, the reader is usable for goals. Nothing here can say how often a team
rushes: there are no clips for shots that did not score, so a high rush share can mean
many rushes, good finishing on them, or few goals of other kinds.
