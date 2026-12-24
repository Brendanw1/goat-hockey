---
published_at: "2026-12-23"
doc_type: synthesis
sport: hockey
---

# NHL data, player-value models and defense pairs: where the frontier is and what to build

Search `NHL defense pair research` to find this note. Project: `~/Projects/goat-hockey`. Seasons are named by start year in code (2025 = 2025-26).

## Main conclusions

1. **Rebuild the player model first.** The current RAPM (regularized adjusted plus-minus) has one row per on-net shot and only one team's skaters. It cannot see how many shots a defenseman prevents. In my test on three of your seasons, a standard stint version was more than twice as repeatable for defensemen's defense (0.48 vs 0.21).
2. **Model pairs by traits, not by pair identity.** I found no pair effect beyond the sum of the two players. The test would have caught a large effect but not a small one. Pooling across pair types (handedness, roles) is the better-powered design.
3. **The least explored public data is goal-replay tracking.** It has every skater and the puck at 10 frames per second, but only for goals. It can describe defensive breakdowns; it cannot rate defenders alone.
4. **Fix two things in the project now.** The "Best duos" numbers use shared ice time inflated 1.85 to 2.43 times. The NHL shift feed is also returning empty responses for many games this season.

Labels used below: **[Tested]** means I ran it on your files. **[Published]** means a source reports it. **[Inference]** is my judgment.

## 1. What data exists

| Data | Coverage | Use | Main catch |
|---|---|---|---|
| Play-by-play | You have 2010 onward | Shots, events, on-ice skaters | Recording changed in 2023-24: [shot locations had their largest yearly shift in 15 seasons](https://puckovertheglass.substack.com/p/something-strange-is-going-on-with) |
| Shift charts | You have 2010 to 2025-26 | Stints, pairs, lines | Feed can [return a successful but empty response](https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/DATA_SOURCES.md) for blocks of games |
| Official time-on-ice reports (HTML) | Same games | Fills shift gaps | One parser matched the shift feed at [0.99998 correlation over 456 player-games](https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/DATA_SOURCES.md) |
| MoneyPuck shots | 2007 onward, [124 attributes per shot](https://moneypuck.com/data.htm) | Independent check | [Non-commercial use with credit](https://moneypuck.com/data.htm); blocked shots excluded |
| NHL EDGE season totals | [2021-22 onward](https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/DATA_SOURCES.md) | Zone time, speed, zone starts | Player-season totals, not game or pair level |
| Goal-replay tracking | [2023-24 onward, about 24,000 goals](https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/DATA_SOURCES.md) | Coverage, spacing, breakdowns | Goals only; undocumented endpoint, no stated terms |
| Big Data Cup 2026 | [Events, shifts and broadcast-derived tracking](https://github.com/bigdatacup/Big-Data-Cup-2026) for several games | Non-goal sequences, method development | Small, anonymized teams |
| All Three Zones | [Over 3,000 games since 2016](https://www.allthreezones.com/) | Entry denials, exits, retrievals | Hand-tracked sample behind a Patreon; I did not check the price |

**[Tested] Current-season gap.** I sampled 22 games from 2026-27. The shift feed was empty for 11, while the HTML report existed for all 22. Your 2024-25 shifts have 1,255 of 1,312 regular-season games. The missing 57 match the [57 empty games others report](https://onice.dev/status/).

**[Tested] Replay access.** One goal from November 27, 2026 downloaded successfully with player ids and coordinates, so the feed is live this season.

## 2. Where the models are

### Expected goals (xG): mature, limited by missing inputs

- Public models cluster together. Reported AUC is [0.784 for onice](https://onice.dev/methodology/) on held-out 2026-27 shots, [0.807 for MoneyPuck](https://moneypuck.com/about.htm) across three seasons, and [0.796 for HockeyStats](https://hockeystats.com/methodology/expected-goals). Test sets differ, and MoneyPuck's seasons overlap its training sample, so this is not a ranking.
- Your 0.7493 covers on-net shots only. The models above use unblocked shots, so the numbers are not comparable.
- Public feeds have [no pre-shot passing or screen data](https://fastrhockey.sportsdataverse.org/articles/nhl-expected-goals-xg-model.html). More tuning is unlikely to beat better inputs. [Inference]
- **[Tested]** The fastRhockey xG column in your local files needs rescaling by season. At 5v5 it expected 6,927 goals in 2023-24 against 5,221 scored.

### Individual value: RAPM remains the base

- The common design uses two rows per stint, an xG-per-60 response, stint-length weights, and separate attack and defense columns ([onice](https://onice.dev/methodology/), [HockeyStats](https://hockeystats.com/methodology/rapm)).
- Prior seasons help. HockeyStats carries forward [0.446 of a forward's offense but only 0.280 of his defense](https://hockeystats.com/methodology/rapm).
- [HockeyViz Magnus 9](https://hockeyviz.com/txt/magnus9EV) is the most ambitious public version. It models shot-rate maps with coach, score, rest, age and prior terms, and it is still additive.
- Shots stabilize ratings. In an early ridge study, year-to-year offense correlation rose from [0.36 with goals to 0.63 with shot attempts](http://arxiv.org/pdf/1201.0317.pdf).
- WAR for defensemen is less stable in most models. One comparison found [0.297 vs 0.383 for Evolving-Hockey WAR and 0.469 vs 0.560 for HockeyStats](https://puckovertheglass.substack.com/p/which-public-war-model-is-most-predictive), defensemen against forwards.

### Action value and tracking: the research edge

- Deep reinforcement learning values each action by its change in next-goal probability ([Liu and Schulte](https://arxiv.org/pdf/1805.11088.pdf)). It credits only the player who acts, so good positioning is invisible.
- Learning the reward from behavior put [32 defensemen in the top 50, against one for the goal-based version](https://ijcai.org/proceedings/2020/464). That is broader coverage, not proof of accuracy.
- A 2026 paper added rink control to expected threat using AHL tracking. It reports [no held-out validation and folds most defense into puck recoveries](https://ecp.ep.liu.se/index.php/linhac/article/download/1643/1434/3409).
- Passing value matched coach ratings better for defensemen ([r = 0.70](https://ecp.ep.liu.se/index.php/linhac/article/view/1645)) than forwards (0.39) in Finnish U20 hockey.
- HockeyStats now uses goal tracking to assign credit, and notes it [lacks tracking for shots that did not score](https://hockeystats.com/methodology/box-war).

## 3. Pairs and lines: what is already known

| Study | Finding | What it leaves open |
|---|---|---|
| [Thomas, Ventura, Jensen, Ma (2013)](https://faculty.wharton.upenn.edu/wp-content/uploads/2015/07/shanejensen.hazardhockey.2013.pdf) | Added the top 1,000 pairs to a goal-rate model; 221 kept a nonzero effect | Goals only; the pair section shows no test of whether effects repeat |
| [Gramacy, Jensen, Taddy (2013)](https://arxiv.org/html/1209.5026v2) | Little evidence of interactions; four nonzero | Goals only |
| [PuckLens](https://pucklens.app/insights) | Season-to-season chemistry: 0.16 for defense pairs, 0.06 for forward pairs | Site analysis, limited method detail |
| [Edgehalla](https://www.edgehalla.com/nhl/prop-lab/line-chemistry-vs-stacking) | Defense-pair excess correlation repeats at 0.12 (n = 184) | Measures fantasy points, not play |
| [Hockey-Graphs handedness study](https://hockey-graphs.com/2016/03/04/quantifying-the-importance-of-handedness/) | Same-handed pairs did worse (p = 0.01, R² = 0.10) | Coach selection; no held-out test |
| [L-RAPM, basketball (2026)](https://arxiv.org/abs/2601.15000) | Shrinks lineups toward the sum of their players; beats raw ratings most when samples are small | Not tested in hockey |

Coaches strongly prefer mixed-handed pairs: [76.2% of 5v5 pair minutes in 2025-26, against about 49% if random](https://www.edgehalla.com/nhl/data-stories/nhl-left-handed-defencemen).

**The gap [Inference]:** I did not find a public study combining an xG stint model, shrunken pair effects, trait-based pairing terms, and a held-out test on new pairs. The nearest public tool is [LB-Hockey's line lab](https://lb-hockey.com/line-compatibility/), which estimates added value from how players' skills interact; I did not review its validation.

## 4. What your data says [Tested]

Setup: 1.30 million 5v5 stints from 2023-24 to 2025-26 regular seasons. My 5v5 ice time matched MoneyPuck at r = 0.998, and on-ice xGA/60 at 0.906.

### Can partners be separated?

Mostly yes. A typical defenseman (400+ minutes) spent 45% to 50% of his 5v5 time with his top partner. The most extreme case each season was about 90%, and those players will stay hard to separate. Each season had 160 to 183 pairs with 200+ minutes, but only 67 to 76 with 400+.

### Stint model against a copy of the current design

| Defensemen, defensive rating | Per-shot design | Stint design |
|---|---:|---:|
| Split-half repeatability (n = 254) | 0.21 | 0.48 |
| Correlation with held-out on-ice xGA/60 (two directions) | 0.14, 0.22 | 0.49, 0.49 |
| Year-to-year repeatability | not run | 0.27, 0.36 |

- The held-out gap had a 95% interval of 0.23 to 0.38. Changing the per-shot penalty from 10 to 3,000 did not close it.
- The reason: shot volume explains about 66% of the variation in defensemen's on-ice xGA/60, and quality per shot explains 34%. The current design sees only quality.
- **Caveats.** I copied the per-shot design with fastRhockey xG at 5v5; I did not rerun your exact model. The held-out target favors a rate model by nature. It also rewards team context: raw on-ice xGA alone scores 0.695. This shows better measurement, not proven isolation of the player.

### Is there a pair effect beyond the two players?

- Raw pair results repeat between half-seasons (0.48 at 200+ minutes per half). After removing individual, opponent and context effects, that falls to -0.05 (n = 181).
- Adding pair terms did not improve held-out prediction at any penalty tried.
- The additive model still predicted 54 **new** 2025-26 pairs at r = 0.64 (95% interval 0.49 to 0.76). Knowing the two players gets you most of the way.

**How large an effect could hide?** I added fake chemistry and reran the test.

| True spread of pair effects (net xG/60) | Repeatability the test would show | Read |
|---:|---:|---|
| 0.1 | -0.01 | Undetectable |
| 0.2 | 0.09 | Borderline |
| 0.3 | 0.22 | Would be visible |
| Observed | -0.05 | No sign of a large effect |

So chemistry with a spread of 0.3 or more is unlikely. Around 0.1 remains possible and would still matter: about 1.7 goals per 1,000 minutes. One handedness estimate is [0.11 xG per 60](https://www.nytimes.com/athletic/545410/2018/09/25/the-tyler-myers-at-left-defence-experiment-what-the-math-our-eyes-and-myers-himself-have-to-say/), right in that hidden range. This is why trait pooling is the better design.

## 5. Problems found in the project

1. **Shared ice time is inflated.** `pair_toi()` in `build_lines_mart.py` groups by game and team but not period, while shift clocks restart each period. Suzuki and Caufield show 3,156 shared minutes; the correct figure is 1,706. Across the eight listed pairs I checked, the error ran from 1.85 to 2.43 times, so the order can change too. The dashboard "Best duos" list and the lines page both read this file.
2. **The RAPM design omits volume and opponents** (`build_rapm_v7.py`, `build_rapm_bake.py`), as tested above.
3. **Missed shots have no xG.** All 406,613 misses in `xg_features_v65` have an empty `xg_v1`.
4. **"Units" mix positions.** Only 4.3% of 2025 two-player units are two defensemen. Use exactly two defensemen at 5v5 instead.
5. **The landscape note is out of date.** It says there is no public shift data or tracking feed.

I changed none of these files.

## 6. Recommended research plan

**Thesis question:** Do NHL defense pairs perform differently from the sum of their players, and can handedness and role explain it for pairs that have never played together?

| Step | Build | Pass before moving on |
|---|---|---|
| 0. Data | 5v5 stint table; HTML fallback for empty shifts; period fix | Ice time matches MoneyPuck at 0.99+; no silent empty games |
| 1. xG | One model on all unblocked shots, with the 2023-24 break handled | Calibrated within each season, not only overall |
| 2. Player model | Stint RAPM: both teams, goalie, score, zone start, prior-season priors | Beats the current model and a no-prior version on a future season; check players who changed teams |
| 3. Pair model | Player effects + handedness + role mix + shrunken pair effect | Lower error than the additive model on new pairs, with an interval |
| 4. Second outcome | EDGE defensive-zone time, adjusted for starts and teammates | Repeats for players who changed teams |
| 5. Tracking | Defender spacing and coverage on goals against | Two raters agree with the labels; no player ranking from goals alone |

Why these choices:

- **Step 3 is publishable either way.** A tight null with a stated detection limit improves on the older goal-based studies.
- **Step 4 is promising.** Post Hockey reports adjusted defensive-zone time repeats at [r = 0.28 for players who moved teams](https://posthockey.com/glossary). It is a separate view of defense that does not depend on xG.
- **Add seasons for step 3.** You already hold 16 seasons of shifts. More pairs per trait group is the cheapest way to detect a 0.1 effect.
- **Hold off on deep reinforcement learning.** Goal-replay data has no non-goal examples, and your public events lack passes.

For forward lines, use the same model with three-forward terms. I did not test lines here.

## 7. What I do not know

- Whether the trait terms help. I did not test handedness or roles.
- How your exact RAPM would change after a rebuild. My comparison was a copy, without goalie or zone-start terms.
- Whether the NHL permits research or commercial use of the replay files. I found no stated terms.
- Two sources I could not fully use: the [NHL space-creation study](https://ecp.ep.liu.se/index.php/linhac/article/view/1036) (abstract only) and the [aging-curve paper](http://arxiv.org/pdf/2110.14017.pdf) (text did not load).

## 8. Decisions needed from you

1. **Is this for a paper, the site, or both?** It decides how strict the pre-registration is, and whether MoneyPuck's non-commercial terms are a problem.
2. **Do you have All Three Zones access?** Entry denials and retrievals would be the best role features for defensemen.

## Reproducing the tests

Scripts and output are in `~/Perplexity/nhl-research-2026-12/probe/`: `stint_probe.py` builds the stints, `analysis.py` runs the tests, and `analysis_full.log` holds the results. They only read from the project.
