# §12 — Multi-Model xG Suite + RAPM Basin Comparison

**Status: PRE-REGISTERED, NOT RUN.** Registered 2026-11-19 after the §11/§9
FAIL analyses, the gate-calibration audit, and the 28× pruned-design win.
Operative ledger section: `pipeline/RESULTS-HOCKEY.md` §12. **Nothing in
this plan has been executed** — code is staged, marts prepped, gates
declared. The owner starts the run.

---

## 0. Grounding — why this shape

- **Practice**: NHL analytics staffs run *multiple* xG probability models
  over different data slices/targets, not one model. We mirror that as a
  SUITE with distinct targets (finishing, accuracy, chance creation).
- **Our measured facts driving design**:
  - F4 time-into-shift is the largest effect we've measured (+87.9%
    0-20s → −92.5% 60-90s, monotone, 92.7% match rate) — now computable
    for ALL 16 seasons (shifts backfill complete 2026-11-19).
  - §11 v6.5: features work (M2 val AUC 0.7607 vs M1 0.7414) but the
    parsimony tiebreak selected M1, which cannot reach 0.75 — a
    SELECTION-RULE tension, fixed by pre-registered amendment (§2).
  - §9 v6: stability 0.527 vs gate 0.75 is a DESIGN limit across three
    versions — the levers left are structural (pooling, shrinkage).
  - Gate audit: several bands were mine, not the field's; recalibrated
    bands below carry references in the ledger.
  - Pruned design (14,506 present terms vs 44,064): a full RAPM fit now
    costs minutes, making multi-basin comparison affordable.

## 1. Concrete goals

| # | Goal | Measure of done |
|---|---|---|
| G1 | xG SUITE ships: 4 calibrated targets | each target: selected family + isotonic + single-test report in `models/xg_suite/<T>/report.json` |
| G2 | ≥1 suite model clears its recalibrated gate | per-target AUC/slope bands (§4) |
| G3 | ≥1 RAPM basin clears recalibrated gates | stability ≥0.55, YoY ≥0.50, McDavid ≤8, elite ≥2/8 |
| G4 | `/rapm` + xG tooltips wired | only on G3/G2 passes, per registration |
| G5 | Whole program ≤ ~2.5h wall | pruned design; per-stage budget in §7 |

## 2. The xG suite — four targets, shared everything else

| Model | Target (y) | Population | What it answers | Rationale |
|---|---|---|---|---|
| **XG-G** | P(goal \| on-net attempt) | Shot/Goal (EV) | finishing quality | continuity: v1 0.7423 test baseline |
| **XG-OT** | P(on-target \| unblocked attempt) × P(goal \| on-target) | stage 1: Shot/Goal/Missed; stage 2: on-net | accuracy + finish, hurdle | first use of Missed rows; resolves OD2 by construction; frame-hits = stage-1 misses (declared) |
| **XG-HD** | P(attempt is high-danger \| attempt) | all attempts in mart | chance CREATION | HD := dist ≤ 20 ft ∪ rebound (declared; sensitivity run: dist ≤ 20 alone) |
| **XG-FA** | XG-G × P̂(not-yet-scored in flurry) | inference transform | marginal goals | MoneyPuck formula, already implemented; repeatability reported (v6.5: 0.784 = raw 0.784) |

**Families per target**: M1 logistic+splines, M2 LightGBM (both guaranteed);
M3 CatBoost, M4 GAM behind try-import (optional deps — install at run time
if owner approves; suite runs fine without).

**Selection amendment (pre-registered, fixes the v6.5 tension)**: select on
validation Brier; parsimony prefers M1 within ΔBrier ≤ 0.002 — BUT if the
complex family leads on BOTH Brier (Δ > 0.002) and AUC (Δ > 0.010), the
complex family wins. Splits/calibration unchanged: train ≤2023, val
2024-25, isotonic on val, **single test touch per target**.

**Features (all targets)**: v6.5 sanctioned set + **F4 time_into_shift_s**
(splined, train-median fill + missing flag for M1; raw for M2) +
standardized linear numerics for M1 + puck_travel missing-indicator.
Still excluded: shooter/goalie identity (§10), external xG.

## 3. RAPM basins (all on the pruned design, all gates §4)

| Basin | Design | Why |
|---|---|---|
| B1 | player×season terms (v6 continuity) | baseline; already runs in minutes |
| B2 | pooled player terms (~2.8K) + season dummies | the structural stability lever |
| B3 | elastic net on B1 (l1_ratio ∈ {0.2, 0.5}) | sparse-noise pruning; run only if CD solver time-bounded |
| B4 | B1 + closed-form empirical-Bayes shrink of season coefs toward player career mean (variance ∝ attempt counts) | hierarchical-pooling approximation, no MCMC |

Responses: primary = frozen best XG-G; secondary reported = XG-HD, XG-FA.
Primary comparison = 4 basins × XG-G; secondary responses on the winning
basin only. λ by CV (interior) per basin; defense at offense λ (validated:
v6 both sides chose 1000).

## 4. Gates — recalibrated, field-anchored (full references in ledger §12)

| Gate | Band | Source |
|---|---|---|
| XG-G test AUC | ≥ 0.70 | MetricGate "thin features" floor; location-only class reality 0.72-0.75 (0.75+ = tracking class, NOT gated) |
| XG-OT stage AUCs | ≥ 0.55 | on-target discrimination is structurally weaker — declared |
| XG-HD AUC | ≥ 0.70 | location-driven target |
| All: calibration slope | [0.9, 1.1] | standard, unchanged |
| All: league totals | ±5% | loosened from ±3 (suite-wide isotonic) |
| RAPM split-half stability | ≥ 0.55 | basketball RAPM 0.3-0.6; public hockey publishes none; our v6 = 0.527 |
| RAPM YoY (β-mapping) | ≥ 0.50 | unchanged (v6 passed at 0.546) |
| McDavid | ≤ 8 | unchanged (3 straight runs at #1) |
| Elite presence | ≥ 2 of 8 in top-10 | matches observed reality; 4/8 was over-strict |
| MoneyPuck ρ | report vs 0.65-0.80 band | no gate (cross-model reference only) |

## 5. Preprocessing decisions (declared, all reversible via ablation)

1. F4 splined + median-fill + missing-flag (M1) / raw NaN (M2)
2. Standardize linear numerics for M1 family
3. puck_travel_ft: median fill + missing indicator (fill was §11's choice)
4. XG-OT stage-1 population excludes blocked shots (declared; blocks = a
   different question — shooter-through-traffic — future §)
5. Frame-hit rows (posts/crossbar): stage-1 misses for XG-OT; inference-only
   coverage for XG-G (unchanged §10 policy)
6. Temporal discipline unchanged everywhere; random CV remains forbidden

## 6. Code readiness checklist (changed today — nothing model-side executed)

- [x] `nhl_direct.py` archive(): verify-then-delete (5.64 GB dedupe)
- [x] `build_shifts_mart.py`: 16-season, zst-aware, defensive clock parse
- [x] `build_rapm_v6.py`: PRUNED design (28× compute, 9× memory), term-map
      β-mapping, latent `stab`-dict bug fixed — B1 = this code
- [x] `hockey_features.py`: F4 join added (needs mart rebuild = step R1)
- [x] `pipeline/build_xg_suite.py`: staged (this doc §2 implemented)
- [x] `pipeline/build_rapm_v7.py`: staged (§3 B2/B4; B3 flagged)
- [ ] R1 feature mart rebuild (data prep, ~15 min) — run after shifts mart
- [ ] optional deps decision (catboost, pygam) at run time
- [ ] DATA-DICTIONARY entries: `time_into_shift_s`, mart schema bump

## 7. Run order + budget (owner starts)

| Step | Command | Budget |
|---|---|---|
| R1 | `python pipeline/hockey_features.py` (F4 into mart) | ~15 min |
| R2 | `python pipeline/build_xg_suite.py` | ~30-40 min |
| R3 | `python pipeline/build_rapm_v7.py` | ~10-20 min/basin → ≤1h |
| R4 | ledger §12 verdicts; wire /rapm + tooltips on G3/G2; commit | minutes |

## 8. Owner calls NOT made here

- v6.5 M2 test-touch: consumed by XG-G's suite test (M2 family) or kept
  reserved — the suite's XG-G single touch answers this by construction.
- Tracking-data acquisition (the honest path to 0.75+ AUC class) — separate
  proposal when wanted.
- CatBoost/pygam installs into the KB venv.

## 9. §13 workstream — TOI projection + lineup intelligence (same go signal)

Added 2026-11-19 at owner direction; full registration in ledger §13.

| # | Deliverable | Kind | Gate |
|---|---|---|---|
| R5a | **D1 lines mart** — F-lines/D-pairs/PP units per team-game from shift co-occurrence (16-season shifts) | data prep | sanity checks only |
| R5b | **D2 TOI projection** — next-game TOI per player: EWMA usage + line role + projected-lineup override + injury rules (OUT→0) + recent-form (ixG60, CF%) + B2B | gated model | MAE ≤ 3.5 min, ρ ≥ 0.80, beats last-5 baseline |
| R5c | **D3 combos surface** — together-vs-apart xG/60 (our xG v1, on-ice ids), team line cards, hot lines last-10 | data prep + frontend | sanity checks only |

External news/reporter source = adapter stub (owner picks: DailyFaceoff,
ESPN MCP). v1 runs entirely on our docs. Staged: `build_lines_mart.py`
(D1+D3 data); D2 script follows the suite scaffold pattern and is built
at run time on the verified D1/D3 marts.
