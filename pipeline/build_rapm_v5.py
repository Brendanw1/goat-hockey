"""§9 v5 RAPM — 17-season pooled, GOAT Hockey xG v1 response (pre-registered).

    python pipeline/build_rapm_v5.py   # -> rapm.json (v2) + gate verdicts

Pipeline: (1) load 17 seasons' EV on-net attempts; (2) §8-normalize; (3)
re-fit the §10-selected model exactly (M1 logistic splines, train ≤2023;
isotonic on 2024-25 val — frozen spec); (4) score every row → our_xg;
(5) offense/defense player×season RAPM on y = our_xg with extended-λ CV;
(6) gates (a) split-half ≥0.75, (b) fit→2024 predict 2025-26 r≥0.50,
(c) McDavid top-8 + elite presence.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import sparse
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.preprocessing import SplineTransformer

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"
MART = ROOT / "hockey_mart" / "data" / "mart"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
SEASONS = list(range(2010, 2026))          # START years; file = _{y+1} (end-year convention, hazard #5)
ELITE = {"Connor McDavid", "Leon Draisaitl", "Nathan MacKinnon", "Nikita Kucherov",
         "Auston Matthews", "Artemi Panarin", "Mikko Rantanen", "Mitch Marner"}
LAM_GRID = [100.0, 1000.0, 10_000.0, 100_000.0]


def ridge_solve(G, b, lam, n_fix):
    A = G + np.eye(G.shape[0]) * lam * (np.arange(G.shape[0]) >= n_fix)
    diag = np.diag(A)
    keep = np.where(diag != 0)[0]
    sol = np.zeros(A.shape[0])
    if len(keep):
        sol[keep] = np.linalg.solve(A[np.ix_(keep, keep)], b[keep])
    return sol


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return -1.0
    return float(np.corrcoef(a, b)[0, 1])


def load_ev_onnet():
    frames = []
    for y in SEASONS:
        d = pq.read_table(EXT / f"play_by_play_{y + 1}.parquet").to_pandas()  # end-year filename
        cols = [c for c in ("event", "secondary_type", "period", "period_type", "game_seconds",
                            "game_id", "home_abbr", "away_abbr", "event_team_abbr", "home_skaters",
                            "away_skaters", "home_score", "away_score", "home_goalie_in",
                            "away_goalie_in", "x", "y", "event_player_1_id", "event_player_1_name",
                            *[f"{side}_on_{i}_id" for side in ("home", "away") for i in range(1, 8)])
                if c in d.columns]
        d = d[cols]
        d = d[(d["event"].isin(("Shot", "Goal")))
              & (d["period_type"] != "SO")
              & (d["home_skaters"].fillna(5) == d["away_skaters"].fillna(5))]
        d["season"] = y
        frames.append(d)
    ev = pd.concat(frames, ignore_index=True)
    ev = ev.sort_values(["game_id", "period", "game_seconds"]).reset_index(drop=True)
    # §8 direction votes
    vc = ev.assign(sgn=np.sign(ev["x"])).groupby(["game_id", "period", "event_team_abbr"])["sgn"] \
           .agg(lambda s: 1.0 if (s > 0).mean() > 0.5 else -1.0).to_dict()
    ev["sign"] = [vc.get((g, p, t), 1.0) for g, p, t in
                  zip(ev["game_id"], ev["period"], ev["event_team_abbr"])]
    ev["nx"] = ev["x"] * ev["sign"]
    ev["ny"] = ev["y"] * ev["sign"]
    ev = ev[np.hypot(89 - ev["nx"], ev["ny"]) <= 105].reset_index(drop=True)
    ev["dist"] = np.hypot(89 - ev["nx"], ev["ny"])
    ev["angle"] = np.degrees(np.arctan2(ev["ny"].abs(), 89 - ev["nx"]))
    # features for the frozen §10 model
    ev["prev_gap_s"] = ev.groupby(["game_id", "event_team_abbr"])["game_seconds"].diff()
    prev_ev = ev.groupby(["game_id", "event_team_abbr"])["event"].shift(1).fillna("none")
    ev["rebound"] = ((ev["prev_gap_s"] <= 3) & prev_ev.isin(("Shot", "Goal"))).astype(float)
    ev["time_since_prev"] = ev["prev_gap_s"].fillna(60.0).clip(upper=60)
    ev["empty_net"] = np.where(ev["event_team_abbr"] == ev["home_abbr"],
                               1 - ev["home_goalie_in"].fillna(1),
                               1 - ev["away_goalie_in"].fillna(1))
    uneven = (ev["home_skaters"] != ev["away_skaters"]).to_numpy()
    ev["is_pp"] = (uneven & np.where(ev["event_team_abbr"] == ev["home_abbr"],
                                     ev["home_skaters"].to_numpy() > ev["away_skaters"].to_numpy(),
                                     ev["away_skaters"].to_numpy() > ev["home_skaters"].to_numpy())).astype(float)
    ev["shot_type"] = ev["secondary_type"].fillna("unk")
    ev["target"] = (ev["event"] == "Goal").astype(float)
    return ev


def fit_frozen_xg(ev):
    """§10 spec: M1 (dist/angle splines + numeric + cats) train ≤2023,
    isotonic calibrated on 2024-25. Returns scoring function."""
    spl = SplineTransformer(n_knots=5, degree=3)
    tr_mask = ev["season"] <= 2023
    spl.fit(ev.loc[tr_mask, ["dist", "angle"]].to_numpy())

    def raw_matrix(frame):
        num = spl.transform(frame[["dist", "angle"]].to_numpy())
        other = frame[["time_since_prev", "empty_net", "rebound", "is_pp"]].to_numpy()
        cats = pd.get_dummies(frame[["shot_type"]], columns=["shot_type"])
        return np.hstack([num, other, cats.to_numpy()]), cats.columns

    # build on the FULL frame so category alignment is global, then slice
    F_all, cat_cols = raw_matrix(ev)
    m1 = LogisticRegression(max_iter=2000, C=1.0)
    m1.fit(F_all[tr_mask.to_numpy()], ev["target"].to_numpy()[tr_mask.to_numpy()])
    iso = IsotonicRegression(out_of_bounds="clip")
    val_mask = ev["season"] == 2024
    p_val = m1.predict_proba(F_all[val_mask.to_numpy()])[:, 1]
    iso.fit(p_val, ev["target"].to_numpy()[val_mask.to_numpy()])
    y_val = ev["target"].to_numpy()[val_mask.to_numpy()]
    print(f"[frozen xG] val AUC {roc_auc_score(y_val, p_val):.4f} "
          f"Brier(raw) {brier_score_loss(y_val, p_val):.5f}")
    return lambda: iso.predict(m1.predict_proba(F_all)[:, 1])


def offense_design(ev, sids=None):
    sids = sids or sorted({int(v) for i in range(1, 8)
                           for v in pd.concat([ev[f"home_on_{i}_id"], ev[f"away_on_{i}_id"]]).dropna().unique()})
    sidx = {pid: i for i, pid in enumerate(sids)}
    hs = (ev["event_team_abbr"] == ev["home_abbr"]).to_numpy()
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        hcol = ev[f"home_on_{i}_id"]
        mh = hcol.notna().to_numpy() & hs
        rr = np.where(mh)[0]
        cc = hcol[mh].astype(int).map(sidx).to_numpy()
        rows.extend(rr); cols.extend(cc); vals.extend([1.0] * len(cc))
        acol = ev[f"away_on_{i}_id"]
        ma = acol.notna().to_numpy() & (~hs)
        ra = np.where(ma)[0]
        cc = acol[ma].astype(int).map(sidx).to_numpy()
        rows.extend(ra); cols.extend(cc); vals.extend([1.0] * len(cc))
    # season split: (skater, season) terms
    season_codes = {y: k for k, y in enumerate(sorted(ev["season"].unique()))}
    n_sk = len(sids)
    n_terms = n_sk * len(season_codes)
    season_arr = ev["season"].to_numpy()
    cols2 = [c * len(season_codes) + season_codes[season_arr[r]] for c, r in zip(cols, rows)]
    # dummies: intercept + score-rel(3) + period(4)
    n_fix = 8
    score_rel = (ev["home_score"].to_numpy() - ev["away_score"].to_numpy()) * np.where(hs, 1, -1)
    base = n_terms
    rows.extend(range(len(ev))); cols2.extend([base] * len(ev)); vals.extend([1.0] * len(ev))
    for k, lab in enumerate(("up", "tied", "down")):
        m = (score_rel > 0) if lab == "up" else (score_rel == 0) if lab == "tied" else (score_rel < 0)
        rows.extend(np.where(m)[0]); cols2.extend([base + 1 + k] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    per = ev["period"].clip(upper=4).to_numpy().astype(int)
    for k in range(1, 5):
        m = per == k
        rows.extend(np.where(m)[0]); cols2.extend([base + 4 + k - 1] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    X = sparse.csr_matrix((vals, (rows, cols2)), shape=(len(ev), n_terms + n_fix))
    return X, sids, season_codes, n_terms, n_fix


def main() -> int:
    ev = load_ev_onnet()
    print(f"EV on-net rows (17 seasons): {len(ev):,}")
    score = fit_frozen_xg(ev)
    ev["our_xg"] = score()
    print(f"our_xg: mean {ev['our_xg'].mean():.4f} sum {ev['our_xg'].sum():,.0f} "
          f"vs goals {ev['target'].sum():,.0f}")

    names = {}
    sub = ev[["event_player_1_id", "event_player_1_name"]].dropna()
    for pid, nm in zip(sub["event_player_1_id"].astype(int), sub["event_player_1_name"]):
        names[pid] = nm

    X, sids, season_codes, n_terms, n_fix = offense_design(ev)
    y = ev["our_xg"].to_numpy()
    G = (X.T @ X).toarray()
    b = X.T @ y
    # λ CV (5-fold, by row blocks)
    folds = np.array_split(np.random.default_rng(9).permutation(len(ev)), 5)
    best_lam, best_mse = None, math.inf
    for lam in LAM_GRID:
        mse = 0.0
        for f in folds:
            fm = np.zeros(len(ev), dtype=bool); fm[f] = True
            Gf = G - (X[fm].T @ X[fm]).toarray()
            bf = b - X[fm].T @ y[fm]
            beta = ridge_solve(Gf, bf, lam, n_fix)
            pred = X[fm] @ beta
            mse += float(((pred - y[fm]) ** 2).sum())
        mse /= len(ev)
        print(f"  λ={lam:>9.0f} CV MSE={mse:.6f}", flush=True)
        if mse < best_mse:
            best_mse, best_lam = mse, lam
    beta = ridge_solve(G, b, best_lam, n_fix)
    cnt = np.asarray((X != 0).sum(axis=0)).ravel()[:n_terms]

    # ---- (a) split-half stability ----
    even = (ev["game_id"] % 2 == 0).to_numpy()
    G_e = (X[even].T @ X[even]).toarray(); b_e = X[even].T @ y[even]
    G_o = (X[~even].T @ X[~even]).toarray(); b_o = X[~even].T @ y[~even]
    be = ridge_solve(G_e, b_e, best_lam, n_fix)
    bo = ridge_solve(G_o, b_o, best_lam, n_fix)
    cnt_e = np.asarray((X[even] != 0).sum(axis=0)).ravel()[:n_terms]
    cnt_o = np.asarray((X[~even] != 0).sum(axis=0)).ravel()[:n_terms]
    both = [i for i in range(n_terms) if cnt_e[i] + cnt_o[i] >= 300]
    stab = corr([be[i] for i in both], [bo[i] for i in both])
    gate_a = stab >= 0.75
    print(f"(a) split-half stability: r = {stab:.3f} over {len(both)} player-seasons — {'PASS' if gate_a else 'FAIL'}")

    # ---- (b) fit ≤2024 → predict 2025-26 xG-for per 60 ----
    fit_mask = (ev["season"] <= 2024).to_numpy()
    G_t = G - (X[~fit_mask].T @ X[~fit_mask]).toarray()
    b_t = b - X[~fit_mask].T @ y[~fit_mask]
    beta_t = ridge_solve(G_t, b_t, best_lam, n_fix)
    pred_rows = X @ beta_t
    test_mask = (ev["season"] == 2025).to_numpy()
    sidx25 = {pid: i for i, pid in enumerate(sids)}
    pred60, act60 = [], []
    sk_cols = X[:, :n_terms]
    season_list = sorted(season_codes)
    s25 = season_codes[2025]
    for pid in sids:
        base_col = sidx25[pid] * len(season_codes) + s25
        on = np.asarray((sk_cols[:, base_col] != 0).todense()).ravel() & test_mask
        n_on = int(on.sum())
        if n_on < 150:
            continue
        pred60.append(60.0 * pred_rows[on].sum() / n_on)
        act60.append(60.0 * y[on].sum() / n_on)
    pc = corr(pred60, act60)
    gate_b = pc >= 0.50
    print(f"(b) YoY (fit≤2024 → 2025-26) xG-for/60: r = {pc:.3f} over {len(pred60)} skaters — {'PASS' if gate_b else 'FAIL'}")

    # ---- (c) sanity: 2025-26 forward ranks ----
    pos_by_pid = pd.read_parquet(MART / "shifts.parquet").groupby("pid")["pos"].first().to_dict()
    s25_terms = []
    for pid in sids:
        col = sidx25[pid] * len(season_codes) + s25
        if col < n_terms and cnt[col] >= 50 and pos_by_pid.get(pid) in ("C", "L", "R"):
            s25_terms.append((col, names.get(pid, str(pid))))
    ranked = sorted(s25_terms, key=lambda t: -beta[t[0]])
    top10 = [nm for _, nm in ranked[:10]]
    elite_hits = sum(1 for nm in ELITE if nm in top10)
    mcd_rank = next((i for i, (_, nm) in enumerate(ranked, 1) if nm == "Connor McDavid"), None)
    gate_c1 = mcd_rank is not None and mcd_rank <= 8
    gate_c2 = elite_hits >= 4
    gate_c = gate_c1 and gate_c2
    print(f"(c1) McDavid rank #{mcd_rank} (≤8) — {'PASS' if gate_c1 else 'FAIL'}")
    print(f"(c2) elite in top-10: {elite_hits}/4 — {'PASS' if gate_c2 else 'FAIL'}")
    print("    top-10:", top10)

    overall = gate_a and gate_b and gate_c
    players = []
    for pid in sids:
        for sy, code in season_codes.items():
            col = sidx25[pid] * len(season_codes) + code
            if col < n_terms and cnt[col] >= 50:
                players.append({"nhl_pid": pid, "season": f"{sy}-{str(sy+1)[2:]}",
                                "name": names.get(pid, str(pid)), "pos": pos_by_pid.get(pid),
                                "off_xg_coef": round(float(beta[col]), 5), "events": int(cnt[col])})
    players.sort(key=lambda p: -p["off_xg_coef"])
    doc = {
        "season": "2010-2026 pooled (EV, GOAT xG v1 response)",
        "model": {"lambda": best_lam, "attempts": len(ev), "terms": len(players),
                  "response": "GOAT Hockey xG v1 (§10 PASS: M1+isotonic)"},
        "gates": {"stability": {"r": round(stab, 3), "pass": bool(gate_a)},
                  "predictive": {"r": round(pc, 3), "pass": bool(gate_b)},
                  "sanity": {"mcdavid_rank": mcd_rank, "elite_hits": elite_hits, "pass": bool(gate_c)},
                  "pass": bool(overall)},
        "players": players,
    }
    (OUT / "rapm.json").write_text(json.dumps(doc, separators=(",", ":"),
                                              default=lambda o: bool(o) if isinstance(o, np.bool_)
                                              else int(o) if isinstance(o, np.integer)
                                              else float(o) if isinstance(o, np.floating) else str(o)))
    print(f"rapm.json: {len(players)} player-seasons | §9 v5 verdict: {'PASS' if overall else 'FAIL'}")
    return 0 if overall else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
