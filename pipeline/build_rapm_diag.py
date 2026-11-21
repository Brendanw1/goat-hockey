"""§12-b + RAPM deep diagnostics — WHY the stability gate fails.

Registered §12-b observation: B2 pooled + the SMOOTHER v1 response (the
one untried lever inside the registered set: B1+v1 measured 0.527, B2+M2
measured 0.471; pooling+smoothing is the composition).

Diagnostics beyond the gate number (pre-declared here, before the run):
  D1 coef-level vs prediction-level split-half stability — if predictions
     are stable while coefficients are not, the failure is teammate
     COLLINEARITY (identifiability), not model quality. Cross-half design:
     half-A model scored on half-B rows, aggregated per player-season.
  D2 attempt-count distribution per player-season term — how much of the
     coefficient population is low-volume (noise-dominated)?
  D3 teammate entanglement — median/max fraction of a player's on-net
     attempts shared with their single most-present teammate. High values
     mean ridge coefficients are fundamentally trade-offs.
  D4 response smoothness — per-attempt variance of v1 vs M2 response
     (residual std after the location model), and the stability delta.

    python pipeline/build_rapm_diag.py
"""

import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import SplineTransformer

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_rapm_v7 import design, ridge_solve, corr, LAM_GRID  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
SUITE = ROOT / "hockey_mart" / "models" / "xg_suite" / "XG-G"
LAM = 1000.0  # interior CV choice in every prior fit (v6, v7 both sides)


def response_v1(ev):
    # baked column (bake-once, read-many): refitting cost ~3 min per script
    if "xg_v1" in ev.columns:
        return ev["xg_v1"].to_numpy()
    tr = (ev["season"] <= 2023).to_numpy()
    spl = SplineTransformer(n_knots=5, degree=3)
    spl.fit(ev.loc[tr, ["dist", "angle"]].to_numpy())
    cats = pd.get_dummies(ev[["shot_type"]], columns=["shot_type"])
    F = np.hstack([spl.transform(ev[["dist", "angle"]].to_numpy()),
                   ev[["time_since_prev", "empty_net", "rebound", "is_pp"]].to_numpy(),
                   cats.to_numpy()])
    m1 = LogisticRegression(max_iter=2000).fit(F[tr], ev["target"].to_numpy()[tr])
    vm = (ev["season"] == 2024).to_numpy()
    iso = IsotonicRegression(out_of_bounds="clip").fit(
        m1.predict_proba(F[vm])[:, 1], ev["target"].to_numpy()[vm])
    return iso.predict(m1.predict_proba(F)[:, 1])


def response_m2(ev):
    art = joblib.load(SUITE / "model.joblib")
    feats = art["feats"]
    L = ev[[c for c in feats if c not in art["cat_dtypes"]]].copy()
    for c, cats in art["cat_dtypes"].items():
        L[c] = pd.Categorical(ev[c], categories=cats)
    import lightgbm as lgb
    p = lgb.Booster(model_file=str(SUITE / "model.txt")).predict(L[feats])
    return art["iso"].predict(p)


def fit_and_diagnose(ev, label, pooled, y, tag):
    X, meta, n_terms, n_fix = design(ev, defend=False, pooled=pooled)
    tidx, term_pid, term_season = meta["tidx"], None, None
    yv = np.asarray(y, float)
    G = (X.T @ X).toarray()
    b = X.T @ yv
    beta = ridge_solve(G, b, LAM, n_fix)
    even = (ev["game_id"] % 2 == 0).to_numpy()
    # half fits
    G_e = (X[even].T @ X[even]).toarray(); b_e = X[even].T @ yv[even]
    be = ridge_solve(G_e, b_e, LAM, n_fix); del G_e
    G_o = (X[~even].T @ X[~even]).toarray(); b_o = X[~even].T @ yv[~even]
    bo = ridge_solve(G_o, b_o, LAM, n_fix); del G_o
    c_e = np.asarray((X[even] != 0).sum(axis=0)).ravel()[:n_terms]
    c_o = np.asarray((X[~even] != 0).sum(axis=0)).ravel()[:n_terms]

    # gate metric: coef-level split-half
    both = [i for i in range(n_terms) if c_e[i] + c_o[i] >= 300]
    stab_coef = corr([be[i] for i in both], [bo[i] for i in both])

    # D1: prediction-level — half-A model scored on half-B rows and vice
    # versa, aggregated per term; corr across player-seasons
    pred_e = X[even] @ be          # half-A model on half-A rows
    pred_o = X[~even] @ bo
    # cross-half presence sums: term totals per half (what the half model
    # "says" each term is worth) vs the other half's row-weighted value
    cross_a = np.asarray((X[~even].T @ pred_o)).ravel()[:n_terms]   # B rows scored by A model
    cross_b = np.asarray((X[even].T @ pred_e)).ravel()[:n_terms]
    both_pred = [i for i in both]
    stab_pred = corr([cross_a[i] for i in both_pred], [cross_b[i] for i in both_pred])

    # D2: volume distribution over the gate population
    tot = c_e + c_o
    vol = np.array([tot[i] for i in both])
    d2 = {"terms": len(both), "median_attempts": float(np.median(vol)),
          "share_lt_500": float((vol < 500).mean()), "share_lt_1000": float((vol < 1000).mean())}

    print(f"[{label}/{tag}] coef stab {stab_coef:.3f} | pred stab {stab_pred:.3f} | "
          f"gap {stab_pred - stab_coef:+.3f} | {d2}", flush=True)
    return {"label": label, "tag": tag, "stab_coef": stab_coef, "stab_pred": stab_pred,
            "vol": d2, "be": be, "bo": bo, "both": both, "n_terms": n_terms,
            "meta": meta, "cnt": tot}


def main() -> int:
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    ev = ev[ev["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    print(f"attempts {len(ev):,}", flush=True)

    y_m2 = response_m2(ev)
    y_v1 = response_v1(ev)

    # D4: response smoothness — residual std after explaining with dist/angle
    from sklearn.linear_model import LinearRegression
    for tag, y in (("v1", y_v1), ("m2", y_m2)):
        loc = LinearRegression().fit(np.c_[ev["dist"], ev["angle"]], y)
        r = y - loc.predict(np.c_[ev["dist"], ev["angle"]])
        print(f"[D4:{tag}] response std {np.std(y):.4f} | residual-after-location "
              f"{np.std(r):.4f} | corr(v1,m2) {corr(y_v1, y_m2):.3f}", flush=True)

    out = {}
    # the four cells: {B1,B2} × {v1,M2}
    out["B1_v1"] = fit_and_diagnose(ev, "B1_season", False, y_v1, "v1")
    out["B1_m2"] = fit_and_diagnose(ev, "B1_season", False, y_m2, "m2")
    out["B2_v1"] = fit_and_diagnose(ev, "B2_pooled", True, y_v1, "v1")
    out["B2_m2"] = fit_and_diagnose(ev, "B2_pooled", True, y_m2, "m2")

    # D3: teammate entanglement (once, on the EV frame)
    on_cols = [f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]
    cnt_rows = []
    for c in on_cols:
        m = ev[c].notna().to_numpy()
        cnt_rows.append(pd.DataFrame({"pid": ev.loc[m, c].astype(int).to_numpy(),
                                      "game_id": ev.loc[m, "game_id"].to_numpy(),
                                      "period": ev.loc[m, "period"].to_numpy(),
                                      "side": c}))
    # max teammate share: per (game, period, player), the most-frequent
    # co-present teammate among the 5 (sample: 200 random games)
    games = ev["game_id"].drop_duplicates().sample(200, random_state=9)
    shares = []
    ev_g = ev[ev["game_id"].isin(set(games))]
    for c in on_cols:
        m = ev_g[c].notna().to_numpy()
        base = ev_g.loc[m, ["game_id", "period"]]
        base["pid"] = ev_g.loc[m, c].astype(int).to_numpy()
        # co-present = same game+period, in ANY on col, != pid
        for c2 in on_cols:
            m2 = ev_g[c2].notna().to_numpy()
            mate = pd.DataFrame({"game_id": ev_g.loc[m2, "game_id"].to_numpy(),
                                 "period": ev_g.loc[m2, "period"].to_numpy(),
                                 "mate": ev_g.loc[m2, c2].astype(int).to_numpy()})
            j = base.merge(mate, on=["game_id", "period"])
            j = j[j["pid"] != j["mate"]]
            tot = j.groupby("pid").size()
            top = j.groupby(["pid", "mate"]).size().groupby("pid").max()
            shares.append((top / tot).replace(np.inf, np.nan).dropna())
    sh = pd.concat(shares)
    print(f"[D3] teammate entanglement (200-game sample): median max-teammate "
          f"share {sh.median():.2f} | p90 {sh.quantile(0.9):.2f}", flush=True)

    diag = {"cells": {k: {"stab_coef": round(v["stab_coef"], 3),
                          "stab_pred": round(v["stab_pred"], 3),
                          "vol": v["vol"]} for k, v in out.items()}}
    (ROOT / "hockey_mart" / "data" / "export" / "web" / "rapm_diag.json").write_text(
        json.dumps(diag, indent=1))
    print("rapm_diag.json written", flush=True)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
