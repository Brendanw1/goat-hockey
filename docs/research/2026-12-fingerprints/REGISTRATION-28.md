# §28 — PRE-REGISTERED (2026-12-24, before any run): what a team fingerprint page may show

§26 F1 failed: 22 style traits do not repeat well enough as a set. Six did reach
r >= 0.40 between odd and even road games: wide-angle share, slap-shot share and
defenseman share of a team's own attempts, defenseman share of attempts against,
and attempts per 60 for and against. F2 (a team can be recognised) and F3 (style
moves when the coach changes) passed on those six; F4 (style travels with the
coach) passed at p = 0.032 after two voided runs, so it is suggestive.

Those six were picked on the same seasons used here. Seasons, population and
definitions are those of §26: 5v5, goalies in, regular season, unblocked attempts,
2010-11 to 2025-26, ROAD games only so a home scorer's habits do not count as style.

Nothing from the page has been computed before writing this.

| Gate | Test | Pass | If it fails |
|---|---|---|---|
| P1 recount | The six traits for 2010-11, 2017-18 and 2025-26, recounted from the play-by-play by separately written code | every team within 0.001 on shares and 0.1 on pace | page does not ship |
| P2 honest band | Reliability estimated on 2010-11 to 2017-18 only. On 2018-19 to 2025-26, predict each team's even-game value from its odd-game value with a 95% band | each trait covers 90% to 98% | bands are widened to the error seen, and the page says so |
| P3 closest matches | For each team, rank the others by distance on odd road games. Where do its three closest sit in the even-game ranking? (0 = closest, 1 = furthest, 0.5 = chance) | mean <= 0.35 and the 95% range, resampling seasons, below 0.5 | no "similar teams" on the page |
| P4 coach stop to stop | §26 F4 moves only. Mean absolute gap on each trait between a coach's old and new team, against the gap between the old team and a random team that season | reported, no gate | the coach view carries a caution either way |

Shown on the page whatever happens: the measured value, the league average, the
band, and a line saying style is not quality. Not shown: the 16 traits that did not
repeat, goal shares, rush, entries, and any claim that a coach caused a style.

The season in progress is not covered: its play-by-play is not in the source files.
