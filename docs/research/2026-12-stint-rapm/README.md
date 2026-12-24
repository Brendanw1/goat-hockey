# Stint RAPM, pair minutes and blue-line crossings — review package

Built 2026-12-23/24 by Perplexity. **Nothing here is applied, committed or published.**
Tests were written down in `REGISTRATION.md` before any model was fitted (hash and time in `out/registration.sha`).

## Verdict

| Piece | Result | Recommendation |
|---|---|---|
| Pair minutes ("Best duos", /lines) | fixed; 60 of 60 pairs match an independent count | apply |
| Stint RAPM | all six gates pass | replace the live RAPM |
| Blue-line crossings, for and against | zone time passes, entry counts **fail** | do not publish as zone entries |

## Pipeline

```
shifts.parquet + play-by-play ─► build_stints.py ─► stints (15 seasons, 5v5)
                                                     ├─► run_rapm.py       gates S0-S4
                                                     ├─► run_crossings.py  gates E1-E3
                                                     └─► run_career.py     gate S5, out/rapm.json
build_lines_mart.py ─► period_fix.patch ─► run_period_fix.py ─► out/lines_xg.json
```

## 1. Pair minutes

The period bug was one of six faults in the same number. All six are in `code/period_fix.patch`.

1. Shifts from different periods were counted as overlapping.
2. Duplicated shift rows counted twice.
3. 134 games with no xG were in the minutes (82 playoff, 52 regular season).
4. Minutes were all situations while the xG is even strength only.
5. Goalies missing from today's rosters were treated as skaters. This also put a goalie in 10.8% of the units in `lines.parquet`.
6. Traded players' minutes as opponents counted as shared.

Suzuki and Caufield go from 3,156 to 1,025 shared minutes, and from 0.64 to 1.98 xG per 60. On average the old minutes were 2.9 times too high. My first two versions failed the independent count; the final one matches on every pair.

The home page tile "Best duos" also shows the first five pairs in file order, which is shared games, not the best five. `code/web_copy_pairs.patch` sorts it.

## 2. Stint RAPM

Each row is a stretch of 5v5 with no change of players, from one team's attacking side. The model holds constant teammates, opponents, the defending goalie, score, home ice, period and faceoff zone.

| Gate | Needed | Result | |
|---|---|---|---|
| S0 recovers known answers | r ≥ 0.95 | 0.995 to 0.997 | PASS |
| S0 ice time vs MoneyPuck 2025-26 | r ≥ 0.99 | 0.999 | PASS |
| S1 defense repeats, defensemen | beats live design 4 of 4, mean ≥ 0.40 | 4 of 4, mean 0.49 vs 0.38 | PASS |
| S2 offense repeats | ≥ 0.55 in 3 of 4 | 0.61, **0.54**, 0.57, 0.61 | PASS |
| S3 traded players, next season | better than raw on-ice results on average | +0.07 (95% range 0.01 to 0.13), 3 of 4 windows | PASS |
| S4 goalie terms help goals minus xG | 3 of 4 | 4 of 4 | PASS |
| S5 face validity | McDavid ≤ 8, elite ≥ 2 | McDavid 1, elite 4 of 8 | PASS |

| Window | Defense repeats, D: new / live | Traded players: new / raw | n traded |
|---|---|---|---|
| 2010-13 | 0.38 / 0.33 | 0.21 / 0.25 | 150 |
| 2014-17 | 0.56 / 0.36 | 0.18 / 0.08 | 102 |
| 2017-20 | 0.43 / 0.38 | 0.35 / 0.29 | 94 |
| 2020-23 | 0.57 / 0.44 | 0.40 / 0.26 | 131 |

What to know before trusting it:

- **Traded players are the weakest pass.** The gain is real on average but small, and 2010-13 went the other way.
- **Goalie terms help only a little.** Goalie ratings barely repeat between halves of the same window (0.04 to 0.30), so `out/goalie_terms.csv` is not for display.
- **Career numbers mix ages.** One rating covers a player's whole career.
- **The stability badges are not like for like.** The live page's 0.574 / 0.404 and the new 0.703 / 0.575 use different player pools. The table above is the fair comparison.
- **Values are larger.** McDavid goes from +9.1 to +16.8 xG per 82 games. The new model counts shot volume; the live one only sees shot quality.
- **The live file drops defensive players.** It keeps the top 1,000 by offense, so Adam Pelech and Jonas Brodin are missing. The new file keeps all 1,480 skaters with 100+ games.
- A goal ends its stint, so the faceoff columns are partly caused by goals. Removing them barely changes ratings (r ≥ 0.98).

## 3. Blue-line crossings

The NHL feed does not record zone entries. These are inferred from where consecutive events happen.

| Gate | Needed | Result | |
|---|---|---|---|
| E1 offensive-zone time vs NHL EDGE, 593 skaters | r ≥ 0.70 | 0.80 | PASS |
| E2 entries vs hand-tagged games (20 team-games) | r ≥ 0.60 | **0.49** | **FAIL** |
| E3 ratings repeat | mean ≥ 0.40 each | exit for 0.55, entry for 0.46, exit against 0.50, entry against 0.46 | PASS |

The method finds 44% as many entries as were hand-tagged. 70% of those it finds are within 10 seconds of a real one. It misses quick in-and-out trips, and cannot tell a carry from a dump-in. The hand-tagged sample is small, and hits had to be approximated there.

`out/crossing_ratings_2023_25_EXPERIMENTAL.csv` has all four ratings per skater for your own exploration. Negative "against" is good. Tagged data: [Big Data Cup 2026](https://github.com/bigdatacup/Big-Data-Cup-2026). Method: [HockeyViz blue-line traversals](https://hockeyviz.com/txt/bluelineTraversals).

## 4. Found on the way, not fixed: mislabelled seasons

`play_by_play_2014` to `2018` each hold the season after the one in their name. So `xg_features_v65.parquet` has no 2013-14, counts 2018-19 twice, and labels 2014-15 to 2018-19 a year early. This reaches the xG model, the live RAPM and component GAR. The new RAPM avoids it by reading game ids. Fixing the rest means pulling 2013-14 and re-running published models.

## Apply (from the repo root, after review)

```bash
S=staged/2026-12-stint-rapm
# pair minutes
git apply $S/code/period_fix.patch $S/code/web_copy_pairs.patch
cp $S/out/lines_xg.json hockey_mart/data/export/web/lines_xg.json
# RAPM
git apply $S/code/web_copy_rapm.patch
cp $S/out/rapm.json hockey_mart/data/export/web/rapm.json
```

- The nightly job at 06:30 publishes whatever is in `export/web`, so copying the files puts them live.
- Deploy the text changes at the same time, or the RAPM page will still say opponents are not adjusted for.
- Do not re-run `build_rapm_bake.py` afterwards; it would overwrite the new file.
- Copy the registration and verdict into the ledger as §24; the RAPM page text points there.
- `lines.parquet` also changes when the patched script runs, and `build_toi_projection.py` reads it.
