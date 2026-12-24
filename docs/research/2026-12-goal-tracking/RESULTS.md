# Rush goals from the NHL's goal tracking: results (§29)

2026-12-24. Test: [REGISTRATION-29.md](REGISTRATION-29.md). Open points settled before
running: [READER-NOTES-29.md](READER-NOTES-29.md). Code `staged/2026-12-goal-tracking/code/`,
numbers `staged/2026-12-goal-tracking/out/*.json`.

**Usable for goals. Not usable as a team habit.** Five of six gates pass.

| Gate | Result | Needed | Verdict |
|---|---|---|---|
| G1 clips agree with the event log | median gap 3.0 ft (90% within 9.4), 97.7% of 24,073 goals usable | 4 ft, 97% | PASS |
| G2 finds entries | 91.0% of 1,272 tagged entries; the same search 10 s earlier finds 10.4% | 85% | PASS |
| G3 controlled or dumped | balanced accuracy 0.866 (95% 0.837-0.895) on 552 entries from five unseen games | 0.80 | PASS |
| G4 league size | 36.2% of 15,458 five-on-five goals are rushes; Edgehalla has about 35% | within 5 points | PASS |
| G5 team counts, 2025-26 | r = 0.84 with Glin's counts, all 32 teams | 0.70 | PASS |
| G6 team habit | odd against even games r = 0.17 (95% -0.01 to 0.33) | 0.40 | FAIL |

By season the share is 35.5%, 36.9% and 36.1%: flat, as Edgehalla found.

## What it says
- **Our event-log rules miss most rushes.** The rush flag in the live xG model
  (`rush_v2`) finds 1.1% of tracked rush goals. The §27 rule finds 36.6%, and 68% of the
  goals it marks are rushes on the clips.
- **A team's rush share is mostly luck in one season.** Teams run from 26% to 47%, a
  spread of 4.5 points; 3.8 would appear by chance with about 161 goals each.
  It stays off the team and coach pages.
- **83% of rush goals had the puck in the scoring team's own zone earlier in the clip.**
  All Three Zones has 65% starting there. Not the same thing: a regroup in the neutral
  zone counts as neutral by hand, but the puck may have been deeper earlier.

## What it does not say
- Goals only. No clip exists for a shot that did not score, so nothing here is a rush
  rate, a success rate or an expected-goals input.
- 36% is below the 47.8% All Three Zones tagged by hand for 2021-22. Seasons differ and
  so does the definition; moving the limit from 6 to 10 seconds gives 41.0%, so the time
  limit alone does not close the gap.
- 5.2% of goals have under 6 s of puck track and no entry in it (6.5% in 2023-24, 4.3% in
  2025-26). Some are rushes. Without short clips the share is 37.4%.
- G2 and G3 were graded on tracking taken from broadcast video. The league's clips come
  from sensors, and no hand tags exist for them.
- The reader misses 16% of controlled entries and calls 11% of dump-ins controlled.
- 2.3% of goals are left out: no clip (0.7%) or the scorer is missing from it (1.7%). The
  second kind is partly a limit of our packing, which keeps seven players a side and drops
  late line changes.
- G4 and G5 compare against people using the same clips. They check the reader, not the clips.

## Needs Brendan
`staged/2026-12-goal-tracking/out/review_24_goals.csv` has 24 goals with NHL.com replay
links: six unclear carried or dumped, six near the 6-second limit, six quick shots off a
dump-in and six clear rushes. His call on each would grade the reader on real clips.

## Sources
- Kervin, NHL Goal Event Tracking Data: https://doi.org/10.5281/zenodo.21608977
- Big Data Cup 2026: https://github.com/bigdatacup/Big-Data-Cup-2026 (non-profit research use)
- Edgehalla: https://www.edgehalla.com/nhl/data-stories/nhl-rush-chances-history
- Glin: https://danielglin.github.io/jekyll/update/2026/05/04/defining-rush-goals-puck-tracking-data.html
- All Three Zones: https://allthreezones.substack.com/p/what-a-rush
