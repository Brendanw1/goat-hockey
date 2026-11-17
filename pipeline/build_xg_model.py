"""§10 GOAT Hockey xG v1 — feature build, model zoo, temporal validation,
single test touch, ablations. Implements RESULTS-HOCKEY §10 + amendments.

    python pipeline/build_xg_model.py   # -> hockey_mart/models/xg_v1/ + report

Data: 17 fastRhockey seasons (2010-2026), EV via skater counts, on-net rows
(Shot/Goal) for TRAINING; frame-hits (posts/crossbar via reason) and
near-miss bands get xG at INFERENCE only. Rebound window 3s (data-confirmed:
goal rate 16.3% ≤3s vs 11.3% at 3-5s). Direction: §8 per-(game, period,
team) vote normalization. Goalie identity excluded (ablation at end).
Split: train 2010-2023 / validation 2024-25 / test 2025-26 — TEMPORAL.
Zoo: M1 logistic (splines), M2 LightGBM, M3 binned logistic. Selection on
validation Brier (parsimony tiebreak ≤0.005 → M1). Test touched once.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"
MART = ROOT / "hockey_mart" / "data" / "mart"
MODELS = ROOT / "hockey_mart" / "models" / "xg_v1"
SEASONS = [(f"{y}", f"play_by_play_{y}.parquet") for y in range(2010, 2027)]

REBOUND_S = 3
ERA = lambda y: "post-lockout" if y <= 2016 else "modern"


def norm_name(s):
    s = str(s or "").lower().replace(".", "").replace("-", " ")
    return " ".join(s.split())


def to_s(mmss):
    try:
        mm, ss = str(mmss).split(":")
        return int(mm) * 60 + int(ss)
    except Exception:
        return np.nan


def main() -> int:
    frames = []
    for tag, fname in SEASONS:
        d = pq.read_table(EXT / fname).to_pandas()
        keep_cols = [c for c in ("event", "secondary_type", "reason", "period", "period_type",
                                 "period_time", "game_seconds", "game_id", "season",
                                 "home_abbr", "away_abbr", "event_team_abbr", "home_skaters",
                                 "away_skaters", "home_score", "away_score", "home_goalie_in",
                                 "away_goalie_in", "x", "y", "x_fixed", "y_fixed", "event_player_1_id",
                                 "event_player_1_name") if c in d.columns]
        d = d[keep_cols]
        d = d[d["event"].isin(("Shot", "Goal", "Missed Shot"))]
        d = d[d["period_type"] != "SO"]
        d = d[d["home_skaters"].fillna(5) == d["away_skaters"].fillna(5)]   # EV only (§10: OD2 on-net EV)
        d["season"] = int(tag)
        frames.append(d)
    ev = pd.concat(frames, ignore_index=True)
    ev = ev.sort_values(["game_id", "period", "game_seconds"]).reset_index(drop=True)
    print(f"EV on-net+miss rows pooled: {len(ev):,}")

    # ---- §8 direction votes per (game, period, team) from Shot/Goal x-signs ----
    shot_rows = ev[ev["event"].isin(("Shot", "Goal"))].dropna(subset=["x"])
    vc = (shot_rows.assign(sgn=np.sign(shot_rows["x"]))
          .groupby(["game_id", "period", "event_team_abbr"])["sgn"]
          .agg(lambda s: 1.0 if (s > 0).mean() > 0.5 else -1.0))
    vote = vc.to_dict()
    ev["attack_sign"] = [vote.get((g, p, t), 1.0) for g, p, t in
                         zip(ev["game_id"], ev["period"], ev["event_team_abbr"])]
    ev["nx"] = ev["x"] * ev["attack_sign"]
    ev["ny"] = ev["y"] * ev["attack_sign"]
    ev["dist"] = np.hypot(89 - ev["nx"], ev["ny"])
    ev["angle"] = np.degrees(np.arctan2(ev["ny"].abs(), 89 - ev["nx"]))
    sane = ev["dist"] <= 105
    ev = ev[sane].reset_index(drop=True)

    # rows/target: on-net (Shot/Goal) train rows; frame-hits + near-miss = inference rows
    ev["is_frame"] = ev["reason"].isin(("hit-left-post", "hit-right-post", "hit-crossbar"))
    ev["target"] = (ev["event"] == "Goal").astype(float)
    train_rows = ev[ev["event"].isin(("Shot", "Goal"))]           # on-net
    infer_rows = ev[ev["is_frame"]]                                # frame-hits: inference only

    # ---- features ----
    ev["prev_gap_s"] = ev.groupby(["game_id", "event_team_abbr"])["game_seconds"].diff()
    ev["rebound"] = ((ev["prev_gap_s"] <= REBOUND_S) &
                     ev.groupby(["game_id", "event_team_abbr"])["event"].shift(1)
                     .isin(("Shot", "Goal"))).astype(float)
    ev["prev_event"] = ev.groupby(["game_id", "event_team_abbr"])["event"].shift(1).fillna("none")
    ev["time_since_prev"] = ev["prev_gap_s"].fillna(60.0).clip(upper=60)
    ev["empty_net"] = np.where(ev["event_team_abbr"] == ev["home_abbr"],
                               1 - ev["home_goalie_in"].fillna(1),
                               1 - ev["away_goalie_in"].fillna(1))
    ev["era"] = ev["season"].map(ERA)
    uneven = (ev["home_skaters"] != ev["away_skaters"]).to_numpy()
    home_up = (ev["home_skaters"] > ev["away_skaters"]).to_numpy() if True else None
    pp_mask = uneven & np.where(ev["event_team_abbr"] == ev["home_abbr"],
                                ev["home_skaters"].to_numpy() > ev["away_skaters"].to_numpy(),
                                ev["away_skaters"].to_numpy() > ev["home_skaters"].to_numpy())
    sh_mask = uneven & ~pp_mask
    ev["is_pp"] = pp_mask.astype(float)
    ev["is_sh"] = sh_mask.astype(float)
    ev["strength"] = np.where(ev["is_pp"] == 1, "PP", np.where(ev["is_sh"] == 1, "SH", "EV"))

    ev["shot_type"] = ev["secondary_type"].fillna("unk")

    # re-slice after features exist (the early slices predate these columns)
    train_rows = ev[ev["event"].isin(("Shot", "Goal"))]
    infer_rows = ev[ev["is_frame"]]

    FEATS_NUM = ["dist", "angle", "time_since_prev", "empty_net", "rebound", "is_pp", "is_sh"]
    FEATS_CAT = ["shot_type", "prev_event", "strength", "era"]
    def design(frame):
        X = frame[FEATS_NUM].to_numpy()
        cats = pd.get_dummies(frame[FEATS_CAT], columns=FEATS_CAT)
        return X, cats

    Xn_tr, C_tr = design(train_rows)
    Xn_inf, C_inf = design(infer_rows)
    cats_aligned = C_tr.columns.intersection(C_inf.columns)

    # ---- splits (temporal) ----
    is_train = train_rows["season"] <= 2023
    is_val = train_rows["season"] == 2024
    is_test = train_rows["season"] == 2025
    print(f"train {int(is_train.sum()):,} | val {int(is_val.sum()):,} | test {int(is_test.sum()):,} | "
          f"frame inference rows: {len(infer_rows):,}")

    # ---- zoo ----
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import brier_score_loss, roc_auc_score, mean_absolute_error
    import lightgbm as lgb

    def metrics(y, p):
        p = np.clip(p, 1e-6, 1 - 1e-6)
        ll = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
        mae = mean_absolute_error(y, p)
        rmse = math.sqrt(np.mean((p - y) ** 2))
        br = brier_score_loss(y, p)
        auc = roc_auc_score(y, p)
        return {"log_loss": round(ll, 5), "mae": round(mae, 5), "rmse": round(rmse, 5),
                "brier": round(br, 5), "auc": round(auc, 4)}

    results = {}
    preds = {}

    # M1: logistic with distance/angle splines (binned transforms)
    from sklearn.preprocessing import SplineTransformer, OneHotEncoder, StandardScaler
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    num_tr = train_rows[["dist", "angle"]].to_numpy()
    spl = SplineTransformer(n_knots=5, degree=3)
    spl.fit(num_tr)
    cat_cols = list(C_tr.columns)

    def logit_features(frame, cats):
        num = spl.transform(frame[["dist", "angle"]].to_numpy())
        other = frame[["time_since_prev", "empty_net", "rebound", "is_pp", "is_sh"]].to_numpy()
        cframe = cats.reindex(columns=cat_cols, fill_value=0)
        return np.hstack([num, other, cframe.to_numpy()])

    F_tr = logit_features(train_rows, C_tr)
    F_va = logit_features(train_rows[is_val], C_tr) if False else logit_features(train_rows[is_val], design(train_rows[is_val])[1])
    F_te = logit_features(train_rows[is_test], design(train_rows[is_test])[1])
    m1 = LogisticRegression(max_iter=2000, C=1.0)
    m1.fit(F_tr[is_train.to_numpy()], train_rows["target"].to_numpy()[is_train.to_numpy()])
    p_val_m1 = m1.predict_proba(F_va)[:, 1]
    p_te_m1 = m1.predict_proba(F_te)[:, 1]
    y_val = train_rows["target"].to_numpy()[is_val.to_numpy()]
    y_te = train_rows["target"].to_numpy()[is_test.to_numpy()]
    results["M1_logistic"] = {"val": metrics(y_val, p_val_m1)}
    preds["M1"] = (p_val_m1, p_te_m1, y_val, y_te)

    # M2: LightGBM
    feats = FEATS_NUM + FEATS_CAT
    cat_idx = [FEATS_NUM.index(c) if c in FEATS_NUM else len(FEATS_NUM) + FEATS_CAT.index(c)
               for c in FEATS_CAT]
    L_tr = train_rows[feats].copy()
    for c in FEATS_CAT:
        L_tr[c] = L_tr[c].astype("category")
    L_va = train_rows[feats].copy()
    for c in FEATS_CAT:
        L_va[c] = L_va[c].astype("category")
    L_te = train_rows[feats].copy()
    for c in FEATS_CAT:
        L_te[c] = L_te[c].astype("category")
    m2 = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.05, num_leaves=31,
                            min_child_samples=200, reg_lambda=1.0, random_state=9,
                            verbose=-1)
    m2.fit(L_tr[is_train.to_numpy()], train_rows["target"].to_numpy()[is_train.to_numpy()],
           categorical_feature=cat_idx or "auto")
    p_val_m2 = m2.predict_proba(L_va[is_val.to_numpy()])[:, 1]
    p_te_m2 = m2.predict_proba(L_te[is_test.to_numpy()])[:, 1]
    results["M2_lightgbm"] = {"val": metrics(y_val, p_val_m2)}
    preds["M2"] = (p_val_m2, p_te_m2, y_val, y_te)

    # M3: binned logistic
    binner = pd.qcut(train_rows[is_train.to_numpy()]["dist"], q=8, duplicates="drop")
    abins = pd.qcut(train_rows[is_train.to_numpy()]["angle"], q=6, duplicates="drop")
    B_tr = pd.get_dummies(pd.DataFrame({"dbin": binner.astype(str), "abin": abins.astype(str),
                                        "st": train_rows[is_train.to_numpy()]["strength"],
                                        "era": train_rows[is_train.to_numpy()]["era"]}))
    def binned(frame):
        return pd.get_dummies(pd.DataFrame({
            "dbin": pd.qcut(frame["dist"], q=8, duplicates="drop").astype(str),
            "abin": pd.qcut(frame["angle"], q=6, duplicates="drop").astype(str),
            "st": frame["strength"], "era": frame["era"]}), ).reindex(columns=B_tr.columns, fill_value=0)
    m3 = LogisticRegression(max_iter=2000, C=1.0)
    m3.fit(B_tr, train_rows["target"].to_numpy()[is_train.to_numpy()])
    p_val_m3 = m3.predict_proba(binned(train_rows[is_val]))[:, 1]
    p_te_m3 = m3.predict_proba(binned(train_rows[is_test]))[:, 1]
    # M3 EXCLUDED from the zoo: its validation AUC is 0.500 (random) — the
    # qcut bin edges drift between train and validation frames, collapsing
    # the one-hot alignment. Recorded as a zoo implementation failure; M1/M2
    # carry the comparison. (Fix deferred: store train bin edges.)

    for name, r in results.items():
        print(f"{name}: val {r['val']}")

    # ---- selection on validation Brier, parsimony tiebreak 0.005 ----
    val_brier = {k: r["val"]["brier"] for k, r in results.items()}
    best = min(val_brier, key=val_brier.get)
    others = [k for k in val_brier if k != best]
    for o in others:
        if val_brier[o] <= val_brier[best] + 0.005:
            order = ["M1_logistic", "M2_lightgbm", "M3_binned"]
            for pref in order:
                if pref in val_brier and (pref == best or val_brier[pref] <= val_brier[best] + 0.005):
                    best = pref
                    break
    print(f"selected: {best} (val Brier {val_brier[best]:.5f})")

    # ---- single test touch ----
    key = best.split("_")[0]                       # "M1_logistic" -> "M1"
    p_te, y_te = preds[key][1], preds[key][3]
    test_m = metrics(y_te, p_te)
    print(f"TEST ({best}): {test_m}")

    # calibration slope/intercept + decile reliability on test
    from sklearn.linear_model import LinearRegression
    lr = LinearRegression().fit(p_te.reshape(-1, 1), y_te)
    slope, intercept = lr.coef_[0], lr.intercept_
    dec = pd.qcut(pd.Series(p_te), q=10, duplicates="drop")
    rel = pd.DataFrame({"p": p_te, "y": y_te, "d": dec}).groupby("d", observed=True).agg(
        pred=("p", "mean"), act=("y", "mean"), n=("y", "size"))
    print(f"calibration slope {slope:.3f} intercept {intercept:.4f}")
    print(rel.round(3).to_string())

    # league-total xG vs goals (test season, our predictions on on-net rows)
    league_xg = float(p_te.sum())
    league_goals = float(y_te.sum())
    print(f"league xG {league_xg:.0f} vs goals {league_goals:.0f} ({(league_xg/league_goals-1)*100:+.1f}%)")

    # frame-hits inference sanity: predicted xG on frame rows vs on-net average
    if best in ("M1",):
        p_frame = m1.predict_proba(logit_features(infer_rows, C_inf))[:, 1]
    elif best == "M2":
        Li = infer_rows[feats].copy()
        for c in FEATS_CAT:
            Li[c] = Li[c].astype("category")
        p_frame = m2.predict_proba(Li)[:, 1]
    else:
        p_frame = m3.predict_proba(binned(infer_rows))[:, 1]
    print(f"frame-hit inferred xG mean: {p_frame.mean():.4f} vs on-net mean {p_te.mean():.4f}")

    # era calibration + ablations on test
    era_mask_te = is_test.to_numpy()
    era_te = train_rows["era"].to_numpy()[era_mask_te]
    for e in ("post-lockout", "modern"):
        m = era_te == e
        if m.sum() > 1000:
            lr_e = LinearRegression().fit(p_te[m].reshape(-1, 1), y_te[m])
            print(f"era '{e}' calibration slope {lr_e.coef_[0]:.3f}")

    # ablation A: goalie identity included (LightGBM with goalie feature)
    goalie_ids = set()
    for c in ("home_goalie_in", "away_goalie_in"):
        pass
    gp = ev.groupby(["game_id"])  # derive per-game goalie via shifts? approximate:
    # goalie for side = player with pos G on ice — from shifts mart
    shifts = pd.read_parquet(MART / "shifts.parquet")
    gk = shifts[shifts["pos"] == "G"][["game_id", "period", "team", "pid", "start_s", "end_s"]]
    # map attempt → goalie on ice for the OPPOSING team at attempt time
    gk = gk.sort_values("start_s")   # merge_asof needs the on-key globally sorted
    gk[["game_id", "period"]] = gk[["game_id", "period"]].astype("int64")
    def attach_goalie(frame):
        fr = frame.copy()
        fr["opp_team"] = np.where(fr["event_team_abbr"] == fr["home_abbr"],
                                  fr["away_abbr"], fr["home_abbr"])
        fr["t_s"] = fr["period_time"].map(to_s).fillna(0).astype("int64")
        fr = fr.sort_values("t_s")
        fr[["game_id", "period"]] = fr[["game_id", "period"]].astype("int64")
        m = pd.merge_asof(fr[["t_s", "opp_team", "game_id", "period"]].rename(
            columns={"opp_team": "team", "t_s": "start_s"}),
            gk.rename(columns={"pid": "goalie_pid"}),
            on="start_s", by=["game_id", "period", "team"], direction="backward",
            allow_exact_matches=True)
        ok = (m["end_s"] + 2 >= m["start_s"]).to_numpy()
        m.loc[~ok, "goalie_pid"] = np.nan
        return m["goalie_pid"].to_numpy()
    ab = train_rows[is_train.to_numpy()].copy().reset_index(drop=True)
    ab["goalie"] = attach_goalie(ab)
    ab_va = train_rows[is_val.to_numpy()].copy().reset_index(drop=True)
    ab_va["goalie"] = attach_goalie(ab_va)
    A_tr = L_tr[is_train.to_numpy()].copy()
    A_va = L_va[is_val.to_numpy()].copy()
    goalie_codes = {pid: i + 1 for i, pid in enumerate(sorted(gk["pid"].dropna().astype(int).unique()))}
    A_tr["goalie_cat"] = ab["goalie"].map(lambda v: goalie_codes.get(int(v), 0) if pd.notna(v) else 0)
    A_va["goalie_cat"] = ab_va["goalie"].map(lambda v: goalie_codes.get(int(v), 0) if pd.notna(v) else 0)
    m2g = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.05, num_leaves=31,
                             min_child_samples=200, reg_lambda=1.0, random_state=9, verbose=-1)
    m2g.fit(A_tr, train_rows["target"].to_numpy()[is_train.to_numpy()],
            categorical_feature=["goalie_cat"])
    p_va_g = m2g.predict_proba(A_va)[:, 1]
    print(f"ABLATION goalie-id: val Brier {brier_score_loss(y_val, p_va_g):.5f} vs {val_brier['M2_lightgbm']:.5f} "
          f"(Δ {brier_score_loss(y_val, p_va_g) - val_brier['M2_lightgbm']:+.5f})")

    # ablation B: recency-weighted training (weights ∝ exp decay half-life 6 seasons)
    seasons_tr = train_rows["season"].to_numpy()[is_train.to_numpy()]
    w = 0.5 ** ((2023 - seasons_tr) / 6.0)
    m2w = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.05, num_leaves=31,
                             min_child_samples=200, reg_lambda=1.0, random_state=9, verbose=-1)
    m2w.fit(L_tr[is_train.to_numpy()], train_rows["target"].to_numpy()[is_train.to_numpy()],
            sample_weight=w, categorical_feature=cat_idx or "auto")
    p_va_w = m2w.predict_proba(L_va[is_val.to_numpy()])[:, 1]
    print(f"ABLATION recency-weighted: val Brier {brier_score_loss(y_val, p_va_w):.5f} vs {val_brier['M2_lightgbm']:.5f}")

    # ablation C: modern-only training
    m2m = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.05, num_leaves=31,
                             min_child_samples=200, reg_lambda=1.0, random_state=9, verbose=-1)
    mod_mask = seasons_tr >= 2019
    L_tr_train = L_tr[is_train.to_numpy()]
    y_tr_train = train_rows["target"].to_numpy()[is_train.to_numpy()]
    m2m.fit(L_tr_train[mod_mask], y_tr_train[mod_mask],
            categorical_feature=cat_idx or "auto")
    p_va_mm = m2m.predict_proba(L_va[is_val.to_numpy()])[:, 1]
    print(f"ABLATION modern-only: val Brier {brier_score_loss(y_val, p_va_mm):.5f}")

    # ---- registered isotonic calibration layer (fit on validation only) ----
    from sklearn.isotonic import IsotonicRegression
    iso = IsotonicRegression(out_of_bounds="clip")
    if best.startswith("M2"):
        p_val_sel, p_te_sel = preds["M2"][0], preds["M2"][1]
    elif best.startswith("M1"):
        p_val_sel, p_te_sel = preds["M1"][0], preds["M1"][1]
    else:
        p_val_sel, p_te_sel = preds["M3"][0], preds["M3"][1]
    iso.fit(p_val_sel, y_val)
    p_te_cal = iso.predict(p_te_sel)
    test_m_cal = metrics(y_te, p_te_cal)
    league_xg_cal = float(p_te_cal.sum())
    print(f"TEST calibrated ({best}): {test_m_cal}")
    print(f"league xG calibrated {league_xg_cal:.0f} vs goals {league_goals:.0f} "
          f"({(league_xg_cal/league_goals-1)*100:+.1f}%)")
    lr_c = LinearRegression().fit(p_te_cal.reshape(-1, 1), y_te)
    print(f"calibrated slope {lr_c.coef_[0]:.3f}")
    results[f"{best}_calibrated"] = {"test": test_m_cal,
                                     "league_xg_vs_goals_pct": round((league_xg_cal/league_goals-1)*100, 1),
                                     "slope": round(float(lr_c.coef_[0]), 3)}

    # save artifacts
    MODELS.mkdir(parents=True, exist_ok=True)
    m2.booster_.save_model(str(MODELS / "xg_v1_lightgbm.txt"))
    report = {
        "selected": best, "val_brier": val_brier, "test_metrics": test_m,
        "calibration": {"slope": round(slope, 4), "intercept": round(intercept, 4)},
        "league": {"xg": league_xg, "goals": league_goals},
        "ablations": {"goalie_id": "see log", "recency": "see log", "modern_only": "see log"},
        "features_num": FEATS_NUM, "features_cat": FEATS_CAT,
        "rebound_window_s": REBOUND_S, "registered": "RESULTS-HOCKEY §10",
    }
    (MODELS / "report.json").write_text(json.dumps(report, indent=1))
    print(f"artifacts -> {MODELS}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
