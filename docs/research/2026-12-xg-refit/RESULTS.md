# §31 results: the repaired shot model failed, the minutes fix passed (2026-12-24)

Registered in `REGISTRATION-31.md`, committed as `4fd4461` before any fit. Code and output:
`staged/2026-12-xg-refit/`. Plain-language write-up: `docs/research/2026-12-before-after/`.

| Gate | Found | Result |
|---|---|---|
| Choice, 2024-25 | log loss A 0.27194, B 0.27190 | B |
| Y1 sound alone, 2026-27 | AUC 0.7467, slope 0.981, total -2.4% | PASS |
| Y2 not worse than live | AUC 95% -0.0031 to -0.0004 (needed above -0.003); log loss to +0.0017 (needed below +0.0010) | FAIL |
| Y3 minutes | all players within 1% in both seasons | PASS, second run |
| Y4 five-on-five part | r = 0.99995 | PASS |

The live model stays. The new per-60 rates ship.

## What differs from the plan
- **Y3 failed first**, at 95.3% of 2025-26 players. Shift file 2025020565 also holds a VGK-SJS
  game. It passed after those rows were dropped.
- **Playoffs.** Fault 4 was larger than registered. The old site also counted playoff minutes,
  while playoff shots were never in the shot table. Found after the verdict. `site_before.py`
  measures both parts, and the page's "was" column uses the full old method.
- The live site also lacked 52 of 1,312 regular-season games of 2025-26.
- 276 empty 2026-27 shift charts were filled from the league's HTML reports (3,696 of 3,697
  shifts identical on five games that have both).
- Regular season only is a choice made while building.

## Correction to faults 1 and 5
The registration said every model learned from wrong seasons, and suggested that was the main
fault. It was milder. The live model trained on real seasons, with 2018-19 twice and 2013-14
absent. Dropping one season, for six different seasons, moves 2025-26 AUC between 0.7460 and
0.7492, wider than the live-to-repaired gap. The registered interval did not count that noise.

## After the verdict, not evidence (`out/diagnose2.json`)
Adding 2024-25 to training gave AUC 0.7532 on 2025-26, against 0.7476. Next model: newer
seasons, newly registered, tested on games after 2026-12-22.

## Old rate against new (`out/site_before.json`, 601 skaters, 2025-26)
Mean places moved: C 21.0, L 12.4, R 11.7, D 14.0, under 25 16.1. Correlation with 2026-27
goals per 60, old to new: all 0.665 to 0.691 (gain 95% +0.007 to +0.045), C 0.320 to 0.405,
L 0.366 to 0.475, R 0.118 to 0.145, D 0.424 to 0.459, under 25 0.714 to 0.708. The interval
clears zero for all, C and L only. No pass mark was set.
