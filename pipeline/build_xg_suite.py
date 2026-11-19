"""§12 xG SUITE — four targets, family zoo per target, pre-registered
gates. Implements docs/PLAN-12.md §2. STAGED 2026-11-19 — run on owner
go (R2). Nothing in this file has been executed.

    python pipeline/build_xg_suite.py   # -> hockey_mart/models/xg_suite/<T>/

Targets:
  XG-G  P(goal | on-net attempt)            gate: AUC >= 0.70
  XG-OT P(on-target | unblocked attempt)    gate: AUC >= 0.55   (stage 1)
        x P(goal | on-target)               gate: AUC >= 0.60   (stage 2)
  XG-HD P(attempt is high-danger)           gate: AUC >= 0.70
        HD := dist <= 20ft U rebound  (sensitivity: dist <= 20ft only)
  XG-FA flurry-adjusted XG-G (inference transform; repeatability reported)

Families: M1 logistic+splines, M2 LightGBM (guaranteed); CatBoost/GAM
behind try-import (optional deps). Selection (registered amendment):
val Brier; M1 preferred within Δ <= 0.002, BUT complex family wins when
it leads on BOTH Brier (Δ > 0.002) and AUC (Δ > 0.010). Isotonic on val,
single test touch per target. Splits: train <=2023 / val 2024-25 /
test 2025-26.
"""

import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import brier_score_loss, mean_absolute_error, roc_auc_score
from sklearn.preprocessing import SplineTransformer

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
OUTROOT = ROOT / "hockey_mart" / "models" / "xg_suite"

NUM = ["dist", "angle", "time_since_prev", "empty_net", "rebound", "is_pp", "is_sh",
       "flurry_pos", "puck_travel_ft", "rush_v2", "time_into_shift_s"]
CAT = ["shot_type", "prev_event", "strength", "era"]
SPLINE = ["dist", "angle", "puck_travel_ft", "time_into_shift_s"]
GATES = {"XG-G": 0.70, "XG-OT_s1": 0.55, "XG-OT_s2": 0.60, "XG-HD": 0.70}
LEAGUE_PCT = 5.0
SLOPE = (0.9, 1.1)


def metrics(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return {"log_loss": round(float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), 5),
            "mae": round(float(mean_absolute_error(y, p)), 5),
            "rmse": round(float(math.sqrt(np.mean((p - y) ** 2))), 5),
            "brier": round(float(brier_score_loss(y, p)), 5),
            "auc": round(float(roc_auc_score(y, p)), 4)}


def targets(base):
    """Construct the four target surfaces from the shared mart."""
    onnet = base["event"].isin(("Shot", "Goal"))
    t = {}
    t["XG-G"] = base[onnet].copy()
    t["XG-G"]["y"] = t["XG-G"]["target"]
    # stage 1: on-target over unblocked attempts (Shot/Goal/Missed in mart)
    s1 = base.copy()
    s1["y"] = s1["event"].isin(("Shot", "Goal")).astype(float)  # frame-hit rows = miss
    t["XG-OT_s1"] = s1
    s2 = base[onnet].copy()
    s2["y"] = s2["target"]
    t["XG-OT_s2"] = s2
    hd = base.copy()
    hd["y"] = ((hd["dist"] <= 20) | (hd["rebound"] == 1)).astype(float)
    t["XG-HD"] = hd
    return t


def prep_families(frame):
    """Shared per-target preprocessing (declared §12 §5): F4 median-fill +
    missing flag for the linear family; raw NaN for boosted."""
    med = float(frame.loc[frame["season"] <= 2023, "time_into_shift_s"].median())
    f = frame.copy()
    f["tis_missing"] = f["time_into_shift_s"].isna().astype(float)
    f["tis_fill"] = f["time_into_shift_s"].fillna(med)
    med_pt = float(frame.loc[frame["season"] <= 2023, "puck_travel_ft"].median())
    f["pt_missing"] = f["puck_travel_ft"].isna().astype(float)
    f["pt_fill"] = f["puck_travel_ft"].fillna(med_pt)
    return f, {"tis_median": med, "pt_median": med_pt}


def fit_target(name, frame, artifacts):
    tr = (frame["season"] <= 2023).to_numpy()
    va = (frame["season"] == 2024).to_numpy()
    te = (frame["season"] == 2025).to_numpy()
    y = frame["y"].to_numpy()
    yv, yt = y[va], y[te]
    from sklearn.preprocessing import StandardScaler

    # ---- M1: logistic + splines + standardized linears ----
    spl = SplineTransformer(n_knots=5, degree=3)
    spline_cols = [c + "_fill" if c in ("puck_travel_ft", "time_into_shift_s") else c for c in SPLINE]
    spline_cols = [c if c in frame.columns else c.replace("_fill", "") for c in spline_cols]
    spl.fit(frame.loc[tr, spline_cols].to_numpy())
    lin_cols = [c for c in NUM if c not in SPLINE and c != "time_into_shift_s"] + \
               ["tis_fill", "tis_missing", "pt_missing"]
    lin_cols = [c for c in lin_cols if c in frame.columns]
    sc = StandardScaler().fit(frame.loc[tr, lin_cols].to_numpy())
    cc = None

    def m1_mat(fr):
        nonlocal cc
        cats = pd.get_dummies(fr[CAT], columns=CAT)
        if cc is None:
            cc = list(cats.columns)
        return np.hstack([spl.transform(fr[spline_cols].to_numpy()),
                          sc.transform(fr[lin_cols].to_numpy()),
                          cats.reindex(columns=cc, fill_value=0).to_numpy()])

    F = m1_mat(frame)
    m1 = LogisticRegression(max_iter=2000, C=1.0).fit(F[tr], y[tr])
    pv1 = m1.predict_proba(F[va])[:, 1]

    # ---- M2: LightGBM (raw features; native NaN) ----
    import lightgbm as lgb
    feats = NUM + CAT
    L = frame[feats].copy()
    for c in CAT:
        L[c] = L[c].astype("category")
    m2 = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.05, num_leaves=31,
                            min_child_samples=200, reg_lambda=1.0, random_state=9,
                            verbose=-1).fit(L[tr], y[tr], categorical_feature="auto")
    pv2 = m2.predict_proba(L[va])[:, 1]

    # ---- M3 CatBoost / M4 GAM: optional, behind try-import ----
    extra = {}
    try:
        from catboost import CatBoostClassifier
        m3 = CatBoostClassifier(iterations=600, learning_rate=0.05, depth=6,
                                verbose=False, random_seed=9)
        m3.fit(frame.loc[tr, feats], y[tr], cat_features=CAT)
        extra["M3_catboost"] = float(roc_auc_score(yv, m3.predict_proba(
            frame.loc[va, feats])[:, 1]))
    except ImportError:
        pass

    val = {"M1_logistic": metrics(yv, pv1), "M2_lightgbm": metrics(yv, pv2)}
    for k, v in extra.items():
        val[k] = {"val_auc_only": v}

    # ---- registered selection amendment ----
    best = "M1_logistic"
    b1, b2 = val["M1_logistic"]["brier"], val["M2_lightgbm"]["brier"]
    a1, a2 = val["M1_logistic"]["auc"], val["M2_lightgbm"]["auc"]
    if b2 < b1 - 0.002 and a2 > a1 + 0.010:
        best = "M2_lightgbm"
    print(f"[{name}] val M1 {b1:.5f}/{a1} M2 {b2:.5f}/{a2} -> {best}")

    # ---- freeze + single test touch ----
    if best == "M1_logistic":
        p_te_raw = m1.predict_proba(F[te])[:, 1]
        p_va = pv1
    else:
        p_te_raw = m2.predict_proba(L[te])[:, 1]
        p_va = pv2
    iso = IsotonicRegression(out_of_bounds="clip").fit(p_va, yv)
    p_te = iso.predict(p_te_raw)
    tm = metrics(yt, p_te)
    slope = float(LinearRegression().fit(p_te.reshape(-1, 1), yt).coef_[0])
    league = (p_te.sum() / yt.sum() - 1) * 100 if yt.sum() else float("nan")

    gate_auc = tm["auc"] >= GATES.get(name, 0.70)
    gate_slope = SLOPE[0] <= slope <= SLOPE[1]
    gate_league = abs(league) <= LEAGUE_PCT
    passed = gate_auc and gate_slope and gate_league
    print(f"[{name}] TEST {tm} | slope {slope:.3f} | league {league:+.1f}% | "
          f"gates auc/slope/league {gate_auc}/{gate_slope}/{gate_league} -> "
          f"{'PASS' if passed else 'FAIL'}")

    art = OUTROOT / name
    art.mkdir(parents=True, exist_ok=True)
    if best == "M1_logistic":
        joblib.dump({"spl": spl, "sc": sc, "model": m1, "iso": iso, "cat_cols": cc},
                    art / "model.joblib")
    else:
        m2.booster_.save_model(str(art / "model.txt"))
        joblib.dump({"iso": iso}, art / "model.joblib")
    (art / "report.json").write_text(json.dumps(
        {"selected": best, "val": val, "test": tm, "slope": round(slope, 3),
         "league_pct": round(league, 1), "gates": {"auc": GATES.get(name),
                                                   "pass": bool(passed)}}, indent=1))
    artifacts[name] = {"selected": best, "test_auc": tm["auc"], "pass": bool(passed)}
    return passed


def main() -> int:
    base = pd.read_parquet(MART / "xg_features_v65.parquet")
    frames, prep = targets(base), None
    artifacts = {}
    results = {}
    for name, fr in frames.items():
        f, med = prep_families(fr)
        results[name] = fit_target(name, f, artifacts)
        print(flush=True)

    # ---- XG-FA: flurry transform of XG-G (inference formula) + repeatability ----
    if "XG-G" in artifacts:
        from scipy.stats import spearmanr
        g = frames["XG-G"]
        gr = g[g["season"] <= 2023].groupby("flurry_pos")["y"].mean()
        p_noyet, prod = {}, 1.0
        for pos in (1, 2, 3, 4):
            p_noyet[pos] = prod
            prod *= (1.0 - float(gr.get(pos, 0.0)))
        art = joblib.load(OUTROOT / "XG-G" / "model.joblib")
        print(f"[XG-FA] P(not-yet-scored) by position: "
              + ", ".join(f"p{p}={v:.3f}" for p, v in p_noyet.items()))
        (OUTROOT / "XG-FA").mkdir(parents=True, exist_ok=True)
        (OUTROOT / "XG-FA" / "report.json").write_text(json.dumps(
            {"p_noyet": {str(k): round(v, 4) for k, v in p_noyet.items()},
             "note": "inference transform of XG-G; repeatability in ledger"}, indent=1))
    n_pass = sum(results.values())
    print(f"SUITE: {n_pass}/{len(results)} targets PASS")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
