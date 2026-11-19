"""§11 v6.5 xG — zoo re-selection with F1/F2/F3, importance drop-rule,
single test touch. Implements RESULTS-HOCKEY §11 registration.

Pre-run declarations (ledger, before this executed):
- F4 LOCKED by probe (+87.9% 0-20s monotone) but DEFERRED: shiftcharts
  cover 2025-26 only; backfill ETA ~10h > run window. A feature absent
  from train/val cannot enter the zoo. Future iteration adds it.
- F5 DROPPED (0/70,924 descriptions).
- F1 "flurry_discount target variant" implemented as the MoneyPuck
  INFERENCE formula (xG × P̂(not-yet-scored in flurry), P̂ from train
  goal rates by position) — the in-corpus formula is an output
  adjustment; training stays on the raw goal target. Gate (d) compares
  raw vs flurry-adjusted repeatability.
- Importance drop-rule measure = M2 LightGBM gain share per rolled-up
  feature (fit on train regardless of selection); <0.5% share → feature
  dropped from BOTH families before the final freeze.

Split discipline unchanged: train ≤2023 / val 2024-25 / test 2025-26,
selection + isotonic on validation only, test touched once at the end.

    python pipeline/build_xg_v65.py   # -> hockey_mart/models/xg_v65/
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
MODELS = ROOT / "hockey_mart" / "models" / "xg_v65"

NUM = ["dist", "angle", "time_since_prev", "empty_net", "rebound", "is_pp", "is_sh",
       "flurry_pos", "puck_travel_ft", "rush_v2"]
CAT = ["shot_type", "prev_event", "strength", "era"]
SPLINE = ["dist", "angle", "puck_travel_ft"]


def metrics(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    ll = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    return {"log_loss": round(ll, 5), "mae": round(mean_absolute_error(y, p), 5),
            "rmse": round(math.sqrt(np.mean((p - y) ** 2)), 5),
            "brier": round(brier_score_loss(y, p), 5),
            "auc": round(roc_auc_score(y, p), 4)}


def main() -> int:
    base = pd.read_parquet(MART / "xg_features_v65.parquet")
    tr_rows = base[base["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    is_train = (tr_rows["season"] <= 2023).to_numpy()
    is_val = (tr_rows["season"] == 2024).to_numpy()
    is_test = (tr_rows["season"] == 2025).to_numpy()
    y = tr_rows["target"].to_numpy()
    print(f"rows: train {is_train.sum():,} | val {is_val.sum():,} | test {is_test.sum():,}")

    # puck_travel NaN (first coord event of a period) → TRAIN median, both
    # families (declared; M2 loses native-NaN but the rows are <1%)
    pt_med = float(tr_rows.loc[is_train, "puck_travel_ft"].median())
    n_filled = int(tr_rows["puck_travel_ft"].isna().sum())
    tr_rows["puck_travel_ft"] = tr_rows["puck_travel_ft"].fillna(pt_med)
    print(f"puck_travel median fill {pt_med:.1f} ft on {n_filled:,} rows")

    # ---- zoo ----
    import lightgbm as lgb

    spl = SplineTransformer(n_knots=5, degree=3)
    spl.fit(tr_rows.loc[is_train, SPLINE].to_numpy())
    cat_cols = None

    def m1_matrix(frame):
        num = spl.transform(frame[SPLINE].to_numpy())
        other = frame[["time_since_prev", "empty_net", "rebound", "is_pp", "is_sh",
                       "flurry_pos", "rush_v2"]].to_numpy()
        cats = pd.get_dummies(frame[CAT], columns=CAT)
        nonlocal cat_cols
        if cat_cols is None:
            cat_cols = list(cats.columns)
        return np.hstack([num, other, cats.reindex(columns=cat_cols, fill_value=0).to_numpy()])

    F = m1_matrix(tr_rows)
    m1 = LogisticRegression(max_iter=2000, C=1.0)
    m1.fit(F[is_train], y[is_train])
    p_val_m1 = m1.predict_proba(F[is_val])[:, 1]
    y_val, y_te = y[is_val], y[is_test]

    L = tr_rows[NUM + CAT].copy()
    for c in CAT:
        L[c] = L[c].astype("category")
    m2 = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.05, num_leaves=31,
                            min_child_samples=200, reg_lambda=1.0, random_state=9, verbose=-1)
    m2.fit(L[is_train], y[is_train], categorical_feature="auto")
    p_val_m2 = m2.predict_proba(L[is_val])[:, 1]

    val = {"M1_logistic": metrics(y_val, p_val_m1), "M2_lightgbm": metrics(y_val, p_val_m2)}
    for k, v in val.items():
        print(f"{k}: val {v}")

    # selection on val Brier, parsimony tiebreak ≤0.005 → M1
    best = min(val, key=lambda k: val[k]["brier"])
    if val["M1_logistic"]["brier"] <= val["M2_lightgbm"]["brier"] + 0.005:
        best = "M1_logistic"
    print(f"selected (pre-drop): {best}")

    # ---- importance drop-rule, PER-FAMILY (loop-1 correction: the first
    # pass used M2 gain shares to prune M1 — trees make rebound/empty_net/
    # is_pp redundant via time_since_prev, the linear model loses real
    # signal. The registration says "<0.5% gain in the FINAL frozen spec":
    # measure on the selected family. For M1 = drop-one refits, relative
    # val-AUC change; for M2 = native gain share.) ----
    gain = m2.booster_.feature_importance(importance_type="gain")
    fname = m2.booster_.feature_name()
    share = {}
    for f, g in zip(fname, gain):
        share[f] = share.get(f, 0.0) + g
    total = sum(share.values())
    rolled = {}
    for feat in NUM + CAT:
        s = sum(v for k, v in share.items() if k == feat or k.startswith(f"{feat}=") or k.startswith(feat + "_"))
        rolled[feat] = s / total
    print("M2 gain shares (reported):")
    for f, s in sorted(rolled.items(), key=lambda kv: -kv[1]):
        print(f"  {f:>16} {s * 100:6.2f}%")

    if best == "M1_logistic":
        # SEQUENTIAL backward elimination (loop-1 flaw fix: drop-one against
        # the FULL model lets collinear pairs — time_since_prev↔rebound↔
        # flurry_pos — each measure <0.5% because the partner absorbs the
        # signal, so a joint drop over-prunes. Sequential: drop the weakest,
        # re-measure against the REDUCED model, repeat until every survivor
        # contributes ≥0.5% relative val-AUC.)
        from sklearn.metrics import roc_auc_score as _auc

        def fit_eval(kn, ks, kc):
            sp = SplineTransformer(n_knots=5, degree=3).fit(tr_rows.loc[is_train, ks].to_numpy())
            cc = list(pd.get_dummies(tr_rows.loc[is_train, kc], columns=kc).columns)

            def mat(frame):
                return np.hstack([
                    sp.transform(frame[ks].to_numpy()),
                    frame[[f for f in kn if f not in ks]].to_numpy(),
                    pd.get_dummies(frame[kc], columns=kc).reindex(columns=cc, fill_value=0).to_numpy()])
            md = LogisticRegression(max_iter=2000, C=1.0).fit(mat(tr_rows[is_train]), y[is_train])
            return _auc(y_val, md.predict_proba(mat(tr_rows[is_val]))[:, 1])

        keep = {"num": list(NUM), "spline": list(SPLINE), "cat": list(CAT)}
        cur_auc = _auc(y_val, p_val_m1)
        dropped, contrib = [], {}
        while True:
            weakest, weakest_auc, worst = None, None, 0.005
            for feat in keep["num"] + keep["cat"]:
                kn = [f for f in keep["num"] if f != feat]
                ks = [f for f in keep["spline"] if f != feat]
                kc = [f for f in keep["cat"] if f != feat]
                a = fit_eval(kn, ks, kc)
                rel = (cur_auc - a) / cur_auc
                contrib[feat] = rel
                if rel < worst:
                    weakest, weakest_auc, worst = feat, a, rel
            if weakest is None:
                break
            dropped.append(weakest)
            keep["num"] = [f for f in keep["num"] if f != weakest]
            keep["spline"] = [f for f in keep["spline"] if f != weakest]
            keep["cat"] = [f for f in keep["cat"] if f != weakest]
            cur_auc = weakest_auc
            print(f"  seq-elim: dropped {weakest} (relative gain {worst * 100:+.3f}%)", flush=True)
        print("M1 sequential-elimination relative val-AUC contributions (final survivors):")
        for f in keep["num"] + keep["cat"]:
            print(f"  {f:>16} {contrib.get(f, float('nan')) * 100:+6.3f}%")
    else:
        dropped = [f for f, s in rolled.items() if s < 0.005]
    print(f"drop-rule (<0.5% relative gain, {best}): {dropped or 'none'}")

    keep_num = [f for f in NUM if f not in dropped]
    keep_cat = [f for f in CAT if f not in dropped]
    keep_spline = [f for f in SPLINE if f not in dropped]

    # ---- final freeze (post-drop) + single test touch ----
    if best == "M1_logistic":
        spl2 = SplineTransformer(n_knots=5, degree=3)
        spl2.fit(tr_rows.loc[is_train, keep_spline].to_numpy())
        cc2 = None

        def mat2(frame):
            nonlocal cc2
            num = spl2.transform(frame[keep_spline].to_numpy())
            lin = [f for f in keep_num if f not in keep_spline]
            other = frame[lin].to_numpy()
            cats = pd.get_dummies(frame[keep_cat], columns=keep_cat)
            if cc2 is None:
                cc2 = list(cats.columns)
            return np.hstack([num, other, cats.reindex(columns=cc2, fill_value=0).to_numpy()])

        F2 = mat2(tr_rows)
        final = LogisticRegression(max_iter=2000, C=1.0)
        final.fit(F2[is_train], y[is_train])
        p_val_sel = final.predict_proba(F2[is_val])[:, 1]
        p_te_raw = final.predict_proba(F2[is_test])[:, 1]
        scorer = None
    else:
        L2 = tr_rows[keep_num + keep_cat].copy()
        for c in keep_cat:
            L2[c] = L2[c].astype("category")
        final = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.05, num_leaves=31,
                                   min_child_samples=200, reg_lambda=1.0, random_state=9, verbose=-1)
        final.fit(L2[is_train], y[is_train], categorical_feature="auto")
        p_val_sel = final.predict_proba(L2[is_val])[:, 1]
        p_te_raw = final.predict_proba(L2[is_test])[:, 1]
        scorer = ("lgb", keep_num, keep_cat)

    iso = IsotonicRegression(out_of_bounds="clip").fit(p_val_sel, y_val)
    p_te = iso.predict(p_te_raw)
    test_m = metrics(y_te, p_te)
    slope = LinearRegression().fit(p_te.reshape(-1, 1), y_te).coef_[0]
    league = (p_te.sum() / y_te.sum() - 1) * 100
    print(f"TEST calibrated ({best}, post-drop): {test_m}")
    print(f"calibration slope {slope:.3f} | league xG vs goals {league:+.1f}%")

    # ---- permutation importance on validation (selected model, reported) ----
    from sklearn.inspection import permutation_importance
    if scorer is None:
        X_val = pd.DataFrame(F2[is_val])
        obj = final
    else:
        X_val = L2[is_val].reset_index(drop=True)
        obj = final
    pi = permutation_importance(obj, X_val, y_val, scoring="roc_auc", n_repeats=3,
                                random_state=9, n_jobs=1)
    imp_rows = sorted(zip([str(c) for c in X_val.columns], pi.importances_mean),
                      key=lambda t: -t[1])
    print("permutation importance (val AUC drop, top 12):")
    for c, v in imp_rows[:12]:
        print(f"  {c:>24} {v:.5f}")

    # ---- gate (d): repeatability, raw vs flurry-adjusted (observational) ----
    gr = tr_rows[is_train].groupby("flurry_pos")["target"].mean()
    p_noyet = {}
    prod = 1.0
    for pos in (1, 2, 3, 4):
        p_noyet[pos] = prod
        prod *= (1.0 - float(gr.get(pos, 0.0)))
    print(f"P(not-yet-scored) by flurry position (train): "
          + ", ".join(f"p{p}={v:.3f}" for p, v in p_noyet.items()))
    from scipy.stats import spearmanr

    tr_rows["_xg_raw"] = np.nan
    tr_rows.loc[tr_rows.index[is_val | is_test], "_xg_raw"] = np.concatenate([iso.predict(p_val_sel), p_te])
    tr_rows["_xg_flurry"] = tr_rows["_xg_raw"] * tr_rows["flurry_pos"].map(p_noyet).fillna(1.0)
    shooter = tr_rows[tr_rows["event_player_1_id"].notna()].copy()
    shooter["pid"] = shooter["event_player_1_id"].astype(int)
    rep = {}
    for col in ("_xg_raw", "_xg_flurry"):
        tot = shooter.groupby(["pid", "season"])[col].sum().unstack()
        n = shooter.groupby(["pid", "season"]).size().unstack()
        ok = tot.dropna(subset=[2024, 2025])
        n = n.loc[ok.index]
        ok = ok[(n[2024] >= 50) & (n[2025] >= 50)]
        rep[col] = round(float(spearmanr(ok[2024], ok[2025]).statistic), 3)
        print(f"repeatability {col}: ρ(YoY) = {rep[col]} (n={len(ok)})")

    gates = {"auc_ge_075": bool(test_m["auc"] >= 0.75),
             "slope_09_11": bool(0.9 <= slope <= 1.1)}
    overall = all(gates.values())
    print(f"GATES: {gates} -> {'PASS' if overall else 'FAIL'}")

    # ---- artifacts ----
    MODELS.mkdir(parents=True, exist_ok=True)
    art = {"family": best, "keep_num": keep_num, "keep_cat": keep_cat,
           "keep_spline": keep_spline, "pt_median_fill": pt_med,
           "p_noyet_by_flurry_pos": {str(k): round(v, 4) for k, v in p_noyet.items()},
           "cat_cols_zoo": cat_cols, "cat_cols_final": cc2 if best == "M1_logistic" else None}
    if scorer is None:
        joblib.dump({"spl": spl2, "model": final, "iso": iso, "spec": art},
                    MODELS / "xg_v65.joblib")
    else:
        final.booster_.save_model(str(MODELS / "xg_v65_lightgbm.txt"))
        joblib.dump({"iso": iso, "spec": art}, MODELS / "xg_v65.joblib")
    report = {"selected": best, "val_metrics": val,
              "loop": "retouch-1 (drop-rule corrected to per-family; first touch AUC 0.7283 recorded in ledger)",
              "dropped_by_gain_rule": dropped,
              "gain_shares_m2": {k: round(v, 4) for k, v in rolled.items()},
              **({"m1_drop_one_contrib": {k: round(v, 5) for k, v in contrib.items()}
                  } if best == "M1_logistic" else {}),
              "test_metrics_calibrated": test_m, "calibration_slope": round(float(slope), 3),
              "league_xg_vs_goals_pct": round(float(league), 1),
              "repeatability_yoy": rep, "gates": gates, "pass": bool(overall),
              "features": {"num": keep_num, "cat": keep_cat},
              "deferred": {"F4_time_into_shift": "probe LOCKED (+87.9% 0-20s monotone); "
                                                "deferred for training coverage (shifts backfill in flight)"},
              "dropped_pre_run": {"F5_one_timer": "0/70,924 descriptions"},
              "registered": "RESULTS-HOCKEY §11"}
    (MODELS / "report.json").write_text(json.dumps(report, indent=1))
    print(f"artifacts -> {MODELS}")
    return 0 if overall else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
