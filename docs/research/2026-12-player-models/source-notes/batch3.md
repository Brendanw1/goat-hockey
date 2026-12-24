### c0 source: https://pmc.ncbi.nlm.nih.gov/articles/PMC7447047/
T: “Measuring individual worker output in a complementary team setting: Does regularized adjusted plus minus isolate individual NBA player contributions?” — Shankar Ghimire, Justin A. Ehrlich, and Shane D. Sanders (2020). [Full text supplied, including abstract, article, and peer-review correspondence.]
M: Rows: NBA player-seasons, 2013–14 through 2018–19. Response: ESPN Real Plus Minus (RPM). Main feature: minutes-weighted average RPM of lineup teammates; controls include age and age squared. Estimators: player and season fixed-effects regressions, plus two-stage least squares using lagged teammate RPM as an instrument. Models were also estimated by playing position. Robustness/validation: compare FE and IV estimates; report Cragg–Donald weak-instrument statistics. This statistic addresses instrument strength, not the exclusion restriction.
N: 2,852 player-season observations in the descriptive sample. ; 2,590 observations in the overall fixed-effects regression. ; Overall fixed-effects teammate-RPM coefficient: 0.17 (SE 0.036; p<0.01). ; Overall IV teammate-RPM coefficient: 0.664 (SE 0.138; p<0.01). ; Overall IV first-stage Cragg–Donald Wald F-statistic: 186.58. ; Fixed-effects teammate-RPM coefficients were positive for all five positions; significant for small forwards (0.27, p<0.01) and centers (0.27, p<0.01). ; IV teammate-RPM coefficients were positive across all positions, ranging from 0.548 to 1.185. ; Authors report a point-estimate range of 0.17–0.66 for the overall estimated RPM increase per unit of teammate RPM across their two approaches.
L: The sample is NBA player-seasons, not hockey. The lagged-teammate-RPM instrument’s strength statistic does not establish its exogeneity or exclusion restriction. Player movement is nonrandom, and the authors caution that RPM does not remove out-of-sample lineup complementarity and is not suited to out-of-sample prediction.
P: No player-pair, line-combination, or defenseman analysis is conducted. The general implication for hockey analytics is a hypothesis, not a result: individual adjusted plus-minus estimates may remain associated with teammate quality through complementarity, despite teammate/opponent adjustment. Hockey-specific pair or line effects, and whether the same pattern holds for defensemen, require separate testing.

1 FAIL ToolError: The device did not admit this command (capacity): payload request capacity exhausted

3 FAIL ToolError: The device did not admit this command (capacity): payload request capacity exhausted

### c4 source: http://arxiv.org/pdf/2110.14017.pdf
T: Not identifiable from the supplied acknowledgment excerpt; the PDF URL alone does not provide the paper’s bibliographic details here. [Neither full text nor abstract supplied; only a PDF URL and acknowledgment excerpt.]
M: Not available from the supplied text.
N: 
L: The supplied excerpt contains no study details or results, so substantive claims cannot be extracted reliably.
P: Not available from the supplied text.

5 FAIL ToolError: The device did not admit this command (capacity): payload request capacity exhausted

6 FAIL ToolError: The device did not admit this command (capacity): payload request capacity exhausted

### c7 source: https://hockeyviz.com/txt/xg6
T: “xG6” (Expected Goals, Version 6) — Micah Blake McCurdy, 2022 (results for 2021–2022). [Full text.]
M: Each row represents an unblocked shot; the binary response is goal (1) versus save or miss (0). Predictors include strength and game-state indicators, shot-type-specific location hexes, slapshot distance, shooter and goalie effects, and setter effects. For non-goals, setter identity is imputed from on-ice players; tip locations outside the tip fabric are adjusted. The estimator is generalized ridge logistic regression, with diagonal and spatial-fusion penalties plus priors carried forward from prior seasons. Validation compares next-season predictions using per-shot out-of-sample log loss for versions 5 and 6.
N: The model is fitted to regular seasons from 2007–2008 through 2021–2022. ; Shot-type fabrics cover at least 95% of shots of that type since 2007–2008. ; The author assumes approximately 20% of non-goal shots are unassisted when imputing setters. ; The version comparison covers 1,378,081 unblocked shots from 2008–2022. ; Version 5 out-of-sample log loss: 0.2113035026 per shot. ; Version 6 out-of-sample log loss: 0.2111640278 per shot. ; Reported improvement: 0.000146 per shot.
L: Setter identities are unrecorded for non-goal shots and must be imputed; some tip locations are inaccurate and are heuristically adjusted. Goalie effects are modeled only after shots are taken, excluding goalie influence on shot generation. The reported log-loss gain is small, and the author notes no applicable significance test.
P: The model estimates individual shooter, goalie, and setter effects; it does not report pair, line, or defensive-pair effects. Setter estimates for non-goal shots are position-weighted imputations across eligible on-ice players. Defensemen can contribute as shooters or setters, but the supplied text gives no separate pair, line, or defensemen results.

### c8 source: https://onice.dev/status/
T: “onice data status: updates, coverage and changes”; author not stated; 2026 (page includes updates through 2026-12-08) [Full text of a data-status page, not a research paper.]
M: The page reports processed-game coverage and describes the current metrics. The expected-goals model is gradient boosting trained on the newest seasons. Features include shot location and type, preceding play (including event type, elapsed time, and distance), and time players had spent in their shifts. It says the model was evaluated on a season it had not seen: it distinguished goals from other shots better than the prior model and was better calibrated for the most dangerous shots. No sample definition, response coding, quantitative validation metrics, or fitting details are provided. RAPM is fitted on expected goals, goals, and Corsi shot attempts.
N: Metrics version: 3. ; Expected-goals model: version 12; trained 2026-11-26. ; Coverage table: 600/600 games processed in 2026-27; 1,394/1,394 in 2025-26. ; 2019-20: 1,211 of 1,212 finished games processed. ; 2026-12-08 update: skater Shooting columns gained G-ixG (goals minus shooter expected goals). ; RAPM, GAR, and WAR uncertainty columns were added 2026-12-04; the page says metric values themselves did not change in that update. ; The page states that about two standard errors make a 95% interval. ; For 119 games with empty NHL shift charts, shifts were filled from official NHL time-on-ice reports: 57 from 2024-25 and 62 from 2026-27.
L: This is a product/status page, not a full methods report. It gives no quantitative validation results, model specification, uncertainty-estimation procedure, or independent evaluation details. Coverage is reported as database counts; the page notes that games without shift data can be absent from tables.
P: Lines and pairs are based on who played together at 5v5, rather than ice-time rank; a forward moved to another line is placed with his actual linemates. The power-play unit 1 designation is the team’s top five skaters by power-play time in that game, not the coach’s nominal first unit. The page provides no defenseman-specific pairing results or evaluation.

9 FAIL ToolError: The device did not admit this command (capacity): payload request capacity exhausted

10 FAIL ToolError: The device did not admit this command (capacity): payload request capacity exhausted

11 FAIL ToolError: The device did not admit this command (capacity): payload request capacity exhausted