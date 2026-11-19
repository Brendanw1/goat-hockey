# GOAT Hockey — Model Inventory (NHL)

Three tiers: **CURRENT** (validated, shipped/recorded), **STAGED** (written,
pre-registered, awaiting the run), **FUTURE** (ideas and approaches worth
exploring, with feasibility notes). Companion: `PLAN-12.md` (staged run
plan), `RESULTS-HOCKEY.md` (every verdict), `DATA-DICTIONARY.md` (every
field).

---

## CURRENT — built, measured, recorded

| Model / surface | Status | Key numbers | Where |
|---|---|---|---|
| **xG v1** (M1 logistic-splines + isotonic) | PASS §10, shipped to shot-map tooltips path | test AUC 0.7423, slope 0.993, league −3.0% | `models/xg_v1/` |
| **Shot normalization** (§8) | PROVEN (block-ownership inversion, direction votes) | 191/191 distance sanity | every shot surface |
| **Standings / era analytics** (§1, era page) | EXACT vs official standings | 1988-2026 | `era.json` |
| **Period / rest / B2B effects** (§3, §4) | Recorded verdicts (shot-ramp REFUTED etc.) | | `periods.json` |
| **Odds calibration** (§5) | FAIL(coverage) recorded — sparse BDL odds | ~4% coverage | `odds.json` |
| **RAPM v6** (pruned ridge, xG v1 response, off+def) | FAIL recorded (stability 0.527 vs 0.75 band; YoY 0.546 PASS; McDavid #1) | unwired per registration | ledger §9 |
| **F1 flurry formula** (MoneyPuck reproduction) | Reproduced: 10.8/16.3/22.0/47.4% by position | | ledger §11 |
| **F4 time-into-shift probe** | LOCKED effect, largest measured: +87.9% → −92.5% monotone | 88.1% coverage, 16 seasons | ledger §11/§12 |
| **EDGE skating speed** | Ingested + player pages (speed max, bursts, distance) | 1,041 skater-seasons | `players.json` |
| **Linemates / TOI marts** | Shipped (player profiles) | | `linemates.json` |

## STAGED — written, pre-registered (§12), run on owner go

| Model | Design | Gate (recalibrated) |
|---|---|---|
| **XG-G** goal model (suite) | M1 splines+standardized / M2 LGBM (+CatBoost/GAM optional); F4 now a feature | AUC ≥ 0.70, slope [0.9,1.1], league ±5% |
| **XG-OT** on-target hurdle | stage-1 P(on-target) incl. Missed rows × stage-2 P(goal\|on-target) | ≥ 0.55 / ≥ 0.60 |
| **XG-HD** high-danger chance creation | HD := dist≤20ft ∪ rebound (+sensitivity) | AUC ≥ 0.70 |
| **XG-FA** flurry-adjusted | XG-G × P̂(not-yet-scored); repeatability raw-vs-flurry reported | observational |
| **RAPM B1** player×season (pruned) | v6 continuity, ~min/fit | stab ≥ 0.55, YoY ≥ 0.50, McDavid ≤8, elite ≥2/8 |
| **RAPM B2** pooled career terms | ~2.8K terms + season dummies — the stability lever | same |
| **RAPM B4** empirical-Bayes shrink | B1 + τ=σ²w/σ²b career-mean shrink | same |
| **RAPM B3** elastic net | optional, time-boxed | same |

## FUTURE — extensions and approaches to explore

**Feasible with data in hand (pbp + shifts + box):**
- **Goalie models**: save-probability / GSAx from shot-quality against
  (our xG as input); goalie-adjusted xG (the §10 goalie ablation
  reversed — now as its own model); SPL Open Data goalie data is still
  PARKED and unexplored
- **Zone-entry / transition models**: entry type (carried/dumped) →
  exit → shot chains from pbp event zones — the tracking-data-lite path
- **Finishing-skill surface**: per-player goals-minus-xG residuals,
  repeatability-tested (is finishing a skill? — classic open question we
  can measure)
- **Playmaking / chance-creation**: XG-HD assisted-on; xG-created
  networks (assist linkage exists in pbp)
- **In-game win probability**: clock+score+strength state model from pbp
  (all inputs present) — the missing piece for live odds work
- **Line-combo optimization**: linemates mart + RAPM coefs → which
  pairings over/underperform predicted sum
- **Shift-deployment analysis**: F4 effect inside RAPM design (players
  on for early-shift share = transition usage)

**Needs new data (tracking class):**
- Pre-shot passing/movement (the honest 0.75+ AUC class — MoneyPuck
  divergence is exactly this)
- Player/puck tracking for defensive positioning (current D-RAPM is
  on-ice-attribution only)
- Entry speed/angle detail (EDGE gives skating, not puck)

**Method ideas parked with rationale:**
- Proper Bayesian hierarchical RAPM (MCMC / numpyro) once a basin shows
  promise — B4 is the cheap approximation, the full version gives
  credible intervals per player
- Two-stage shooter+goalie interaction model (identity features enter
  ONLY here, never the base xG — keeps tooltips honest)
- Survival/hazard framing for flurry continuation (time-to-whistle vs
  next shot)
- Aging curves + YoY projection layer on top of stable RAPM (needs B2/B4
  to pass first)
- Stacked ensemble xG only if suite families disagree materially
  (otherwise parsimony wins)

---

*Data status at writing (2026-11-19): BDL trial chain pulling 2017 of
2010-2018 remaining (box scores after; trial closes 2026-11-22 — box
survives the window). All raws verify-then-delete compressed; disk 13 GiB
free.*
