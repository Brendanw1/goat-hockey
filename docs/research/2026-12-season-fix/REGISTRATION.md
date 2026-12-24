# §25 (draft) — PRE-REGISTERED 2026-12-24, before any run: corrected seasons, and what they change

Drafted here because ZCode holds §18-§23. §24 is the stint RAPM.

## The fault
`play_by_play_2014..2018.parquet` on disk each hold the season after the one in
their name. The upstream project has since republished every season with the
right name, including 2013-14, which was never on disk.

## The data (checked before writing this)
Fresh copies of 2010-11 to 2025-26 were downloaded from
github.com/sportsdataverse/fastRhockey-nhl-data (nhl/pbp/parquet). Non-"Change"
events for 2014-15, 2016-17 and 2018-19 match the old files one for one on game
and event number. The `xg` column was re-scored upstream (r = 0.93 with the old
one; the old one summed to about 1.4 goals per goal, the new one to about 1.0),
so old and new `xg` must never be mixed. All seasons are therefore replaced.

## Part A — feature mart
| Gate | Test | Pass |
|---|---|---|
| D1 labels | every season holds only games whose id starts with that season; 16 seasons; 2013-14 present; no game in two seasons | exact |
| D2 nothing else moved | for games in both marts, on-net rows matched on game and event number | >= 99.5% of rows found; distance equal on >= 99.5% |

## Part B — GOAT xG v2 (XG-G only)
Same code, features, splits (train <= 2023, validate 2024, test 2025) and
selection rule as §12. 2025-26 was already touched by §12, so this is a
regression check and not new evidence.

| Gate | Test | Pass |
|---|---|---|
| X1 | §12's own gates: AUC >= 0.70, slope 0.9-1.1, league total within 5% | all |
| X2 | not worse than the live model on the same 2025-26 rows | AUC >= live - 0.002 and Brier <= live + 0.0003 |

Replace the live xG model only if both pass.

## Part C — stint RAPM, §24 Amendment 2
The registered windows of §24 are restored now that 2013-14 exists: U1 = 2010-12,
U2 = 2013-15, U3 = 2016-18, U4 = 2019-21; the forward season is the next one.
New `xg` column throughout. Gates S0-S5, thresholds and code are unchanged; the
"production" comparator is scored with the frozen §10 v1 spec on the corrected
mart. If S0-S5 all pass, this fit is the one published. If any fails, publish
nothing new and report.

## Part D — shared minutes on /lines and player pages
Not a model. `build_linemates.py` drops skaters absent from today's roster file
and merges players who share a name. Pass = every pair shown matches an
independent per-second count within 0.1 minute, and every team's true top 20
pairs are on the page.

## Result, Part A, and Amendment 1 (2026-12-24 09:10, before the RAPM and xG runs)
D1 PASS. **D2 FAIL as written**: 96.67% of on-net rows were found (needed 99.5%);
distance was equal on 99.77% of those found. No game is absent. Upstream
renumbered events in 725 games (493 of them 2025-26, 174 in 2019-20, 57 in
2024-25, 1 in 2010-11), so matching on event number was the wrong key. Matched on game, period,
clock, shooter and event instead, 30,618 of the 30,625 unmatched rows are present.
This second match was designed after seeing the failure, so it explains D2 and
does not turn it into a pass. D2b, run next: distance equal within 1 ft on
>= 99.5% of all rows matched by content. Parts B and C proceed only if D2b passes.

## Results, Parts A-D
- **D2b PASS.** 99.997% of rows found by content; distance agrees.
- **Part B: X1 PASS, X2 FAIL.** The rule picked the logistic model: AUC 0.7322,
  Brier 0.08307, against live 0.7482 and 0.08197 on the same 60,788 shots. The
  live xG stays. It was trained on the mislabelled seasons.
- **Part C: S0-S5 all PASS. Published 2026-12-24.**

| Gate | Result |
|---|---|
| S0 | simulated ratings recovered at r >= 0.996; minutes vs MoneyPuck r = 0.9998 |
| S1 | defense repeats 0.34 / 0.53 / 0.49 / 0.53 vs live design 0.28 / 0.40 / 0.37 / 0.35; mean 0.47 |
| S2 | offense repeats 0.57 / 0.58 / 0.58 / 0.51; 3 of 4 reach 0.55, U4 does not |
| S3 | traded players, new minus raw: +0.04 / +0.05 / +0.02 / -0.00; mean +0.03. A pass, but a thin one |
| S4 | goalie terms help in 4 of 4 |
| S5 | McDavid 1st; 3 of the 8 named players in the top 10 |

- **Part D PASS.** All 1,920 pairs match the independent count; every team's top 20 is right.

## Found while publishing: page links to the wrong person
`build_id_map.py` falls back to last name plus first initial. In the RAPM file 14
skaters pointed at another man's page (Kevan Miller on K'Andre Miller's, Jordie
Benn on Jamie Benn's, both Sebastian Ahos on one). `code/fix_rapm_links.py` drops
those links. `build_id_map.py` itself is NOT fixed, so box-score boards can still
link to the wrong page. `build_rapm_bake.py` would bring the old RAPM back.
