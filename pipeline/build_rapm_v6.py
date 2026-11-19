"""§9 v6 RAPM — 17-season pooled, §11-decided xG response (pre-registered).

Fixes over v5 (all mechanical, from the §9 v5 ledger):
- (b) predictive gate: v4-style EXPLICIT β-mapping — held-out 2025-26 rows
  are scored through the (player, 2024-25) columns (which have trained
  coefficients), never their own untrained (player, 2025-26) columns.
- rank lists (c): ≥150 attempts in the season (v5's small-sample top-10
  inflation); defense fit restored alongside offense (registered design).
- λ must land at a CV interior point; extend the grid once if at boundary.
Response = §11 v6.5 xG if its gates PASS, else frozen xG v1 (same rule as
registration). Gates unchanged: stability ≥0.75 (offense, split-half,
≥300-attempt player-seasons), predictive r ≥0.50 (≥150 attempts each side),
McDavid top-8 forward + ≥4 elite-8 in top-10.

    python pipeline/build_rapm_v6.py   # -> rapm.json v3 + gate verdicts
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import SplineTransformer

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
V65 = ROOT / "hockey_mart" / "models" / "xg_v65"
ELITE = {"Connor McDavid", "Leon Draisaitl", "Nathan MacKinnon", "Nikita Kucherov",
         "Auston Matthews", "Artemi Panarin", "Mikko Rantanen", "Mitch Marner"}
LAM_GRID = [100.0, 1000.0, 10_000.0, 100_000.0]


def ridge_solve(G, b, lam, n_fix):
    """Ridge on normal equations. A = G + λD is symmetric positive-definite
    (λ > 0 on penalized diag; fixed dummies present in G), so Cholesky
    solves it at half LU's cost with no ix_ matrix copy."""
    from scipy.linalg import cho_factor, cho_solve
    A = G + np.eye(G.shape[0]) * lam * (np.arange(G.shape[0]) >= n_fix)
    sol = np.zeros(A.shape[0])
    keep = np.where(np.diag(A) != 0)[0]
    try:
        if len(keep) == A.shape[0]:
            return cho_solve(cho_factor(A, lower=True), b)
        sol[keep] = cho_solve(cho_factor(A[np.ix_(keep, keep)], lower=True), b[keep])
    except np.linalg.LinAlgError:   # float-indefinite edge: fall back to LU
        if len(keep) == A.shape[0]:
            return np.linalg.solve(A, b)
        sol[keep] = np.linalg.solve(A[np.ix_(keep, keep)], b[keep])
    return sol


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return -1.0
    return float(np.corrcoef(a, b)[0, 1])


def score_response(ev):
    """§11 rule: v6.5 xG if PASS else frozen xG v1. Returns (scores, tag)."""
    rep = json.loads((V65 / "report.json").read_text()) if (V65 / "report.json").exists() else {}
    if rep.get("pass"):
        import joblib
        art = joblib.load(V65 / "xg_v65.joblib")
        spec = art["spec"]
        num, cat = spec["keep_num"], spec["keep_cat"]
        if rep["selected"] == "M1_logistic":
            frame = ev.copy()
            frame["puck_travel_ft"] = frame["puck_travel_ft"].fillna(spec["pt_median_fill"])
            F = np.hstack([
                art["spl"].transform(frame[spec["keep_spline"]].to_numpy()),
                frame[[f for f in num if f not in spec["keep_spline"]]].to_numpy(),
                pd.get_dummies(frame[cat], columns=cat)
                .reindex(columns=spec["cat_cols_final"], fill_value=0).to_numpy()])
            p = art["model"].predict_proba(F)[:, 1]
        else:
            import lightgbm as lgb
            L = ev[num + cat].copy()
            for c in cat:
                L[c] = L[c].astype("category")
            bst = lgb.Booster(model_file=str(V65 / "xg_v65_lightgbm.txt"))
            p = bst.predict(L)
        return art["iso"].predict(p), "GOAT xG v6.5 (§11 PASS)"
    # frozen v1 fallback (identical spec to v5's inline re-fit)
    spl = SplineTransformer(n_knots=5, degree=3)
    tr = (ev["season"] <= 2023).to_numpy()
    spl.fit(ev.loc[tr, ["dist", "angle"]].to_numpy())
    cats = pd.get_dummies(ev[["shot_type"]], columns=["shot_type"])
    F = np.hstack([spl.transform(ev[["dist", "angle"]].to_numpy()),
                   ev[["time_since_prev", "empty_net", "rebound", "is_pp"]].to_numpy(),
                   cats.to_numpy()])
    m1 = LogisticRegression(max_iter=2000).fit(F[tr], ev["target"].to_numpy()[tr])
    vm = (ev["season"] == 2024).to_numpy()
    p_val = m1.predict_proba(F[vm])[:, 1]
    y_val = ev["target"].to_numpy()[vm]
    print(f"[v1 fallback] val AUC {roc_auc_score(y_val, p_val):.4f}")
    iso = IsotonicRegression(out_of_bounds="clip").fit(p_val, y_val)
    return iso.predict(m1.predict_proba(F)[:, 1]), "GOAT xG v1 (§11 not passed)"


def design(ev, defend=False):
    """Offense: 1 on shooter-side skaters. Defense: 1 on defender-side.
    Player×season terms + intercept/score-state/period dummies.

    PRUNED design (2026-11-19 audit): only player×season combos that
    actually occur get a column — 14,506 of 44,064 possible terms are
    present (32.9%); the absent 29,558 columns are structurally zero and
    their coefficients are exactly 0 in the unpenalized fit. Solving the
    pruned system is mathematically identical and ~28× cheaper
    (1.7GB/1.0 TFLOP vs 15.5GB/28.5 TFLOP per solve)."""
    if defend:
        team = np.where(ev["event_team_abbr"] == ev["home_abbr"], ev["away_abbr"], ev["home_abbr"])
        ev = ev.assign(event_team_abbr=team)
    season_arr = ev["season"].to_numpy()
    pairs = set()
    for i in range(1, 8):
        for side in ("home", "away"):
            c = ev[f"{side}_on_{i}_id"]
            m = c.notna().to_numpy()
            pairs.update(zip(c[m].astype(int).to_numpy(), season_arr[m]))
    terms = sorted(pairs)
    tidx = {t: k for k, t in enumerate(terms)}
    n_terms = len(terms)
    term_pid = np.array([t[0] for t in terms], dtype=int)
    term_season = np.array([t[1] for t in terms], dtype=int)
    hs = (ev["event_team_abbr"] == ev["home_abbr"]).to_numpy()
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        for side, on in (("home", hs), ("away", ~hs)):
            c = ev[f"{side}_on_{i}_id"]
            m = c.notna().to_numpy() & on
            rr = np.where(m)[0]
            cc = [tidx[(p, s)] for p, s in zip(c[m].astype(int).to_numpy(), season_arr[m])]
            rows.extend(rr); cols.extend(cc); vals.extend([1.0] * len(cc))
    n_fix = 8
    score_rel = (ev["home_score"].to_numpy() - ev["away_score"].to_numpy()) * np.where(hs, 1, -1)
    base = n_terms
    rows.extend(range(len(ev))); cols.extend([base] * len(ev)); vals.extend([1.0] * len(ev))
    for k, lab in enumerate(("up", "tied", "down")):
        m = (score_rel > 0) if lab == "up" else (score_rel == 0) if lab == "tied" else (score_rel < 0)
        rows.extend(np.where(m)[0]); cols.extend([base + 1 + k] * int(m.sum()))
        vals.extend([1.0] * int(m.sum()))
    per = ev["period"].clip(upper=4).to_numpy().astype(int)
    for k in range(1, 5):
        m = per == k
        rows.extend(np.where(m)[0]); cols.extend([base + 4 + k - 1] * int(m.sum()))
        vals.extend([1.0] * int(m.sum()))
    X = sparse.csr_matrix((vals, (rows, cols)), shape=(len(ev), n_terms + n_fix))
    season_codes = {y: k for k, y in enumerate(sorted(set(term_season.tolist())))}
    return X, tidx, term_pid, term_season, season_codes, n_terms, n_fix


def fit_side(ev, defend, label, reuse_lam=None):
    """One side end-to-end with one dense G alive at a time. Returns
    compact results; big intermediates freed before return.

    reuse_lam (optimization, v4 precedent — v4 fit defense at the offense
    λ): skip this side's λ CV and use the offense-selected λ. Identical
    design structure/scale halves the wall clock. The v6 run of
    2026-11-18 did run the defense CV; its selected λ is recorded in the
    ledger next to the offense λ for comparison."""
    X, tidx, term_pid, term_season, season_codes, n_terms, n_fix = design(ev, defend=defend)
    y = ev["our_xg"].to_numpy()
    G = (X.T @ X).toarray()
    b = X.T @ y
    if reuse_lam is not None:
        best_lam = reuse_lam
    else:
        folds = np.array_split(np.random.default_rng(9).permutation(len(ev)), 5)
        grid = list(LAM_GRID)
        while True:
            best_lam, best_mse = None, math.inf
            for lam in grid:
                mse = 0.0
                for f in folds:
                    fm = np.zeros(len(ev), dtype=bool); fm[f] = True
                    Gf = G - (X[fm].T @ X[fm]).toarray()
                    bf = b - X[fm].T @ y[fm]
                    beta = ridge_solve(Gf, bf, lam, n_fix)
                    mse += float(((X[fm] @ beta - y[fm]) ** 2).sum())
                mse /= len(ev)
                print(f"  [{label}] λ={lam:>9.0f} CV MSE={mse:.6f}", flush=True)
                if mse < best_mse:
                    best_mse, best_lam = mse, lam
            interior = grid.index(best_lam) not in (0, len(grid) - 1)
            if interior:
                break
            grid = ([grid[0] / 10] + grid) if grid.index(best_lam) == 0 else (grid + [grid[-1] * 10])
            print(f"  [{label}] λ at boundary, grid extended -> {grid}", flush=True)
    beta = ridge_solve(G, b, best_lam, n_fix)
    cnt = np.asarray((X != 0).sum(axis=0)).ravel()[:n_terms]
    print(f"[{label}] λ={best_lam:.0f} "
          f"({'reused from offense' if reuse_lam is not None else 'interior'}) | "
          f"terms {n_terms:,} (present) | skaters {len(set(term_pid.tolist())):,}", flush=True)

    # split-half stability (computed while G still alive; halves freed eagerly)
    even = (ev["game_id"] % 2 == 0).to_numpy()
    G_e = (X[even].T @ X[even]).toarray(); b_e = X[even].T @ y[even]
    be = ridge_solve(G_e, b_e, best_lam, n_fix)
    del G_e
    G_o = (X[~even].T @ X[~even]).toarray(); b_o = X[~even].T @ y[~even]
    bo = ridge_solve(G_o, b_o, best_lam, n_fix)
    del G_o
    c_e = np.asarray((X[even] != 0).sum(axis=0)).ravel()[:n_terms]
    c_o = np.asarray((X[~even] != 0).sum(axis=0)).ravel()[:n_terms]
    both = [i for i in range(n_terms) if c_e[i] + c_o[i] >= 300]
    stab = corr([be[i] for i in both], [bo[i] for i in both])
    print(f"(a-{label}) split-half stability: r = {stab:.3f} over {len(both):,} player-seasons")
    return {"X": X, "y": y, "beta": beta, "cnt": cnt, "tidx": tidx,
            "term_pid": term_pid, "term_season": term_season,
            "n_terms": n_terms, "n_fix": n_fix,
            "lam": best_lam, "stab": stab, "G": G, "b": b}


def main() -> int:
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    ev = ev[ev["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    print(f"EV on-net attempts: {len(ev):,}")
    ev["our_xg"], response_tag = score_response(ev)
    print(f"response: {response_tag} | mean {ev['our_xg'].mean():.4f} "
          f"sum {ev['our_xg'].sum():,.0f} vs goals {ev['target'].sum():,.0f}")

    names = {}
    sub = ev[["event_player_1_id", "event_player_1_name"]].dropna()
    for pid, nm in zip(sub["event_player_1_id"].astype(int), sub["event_player_1_name"]):
        names[pid] = nm
    pos_by_pid = pd.read_parquet(MART / "shifts.parquet").groupby("pid")["pos"].first().to_dict()

    st = fit_side(ev, defend=False, label="off")
    stab_off = st["stab"]
    gate_a = stab_off >= 0.75

    # ---- (b) predictive: fit ≤2024, score 2025-26 via EXPLICIT β-mapping ----
    X, y = st["X"], st["y"]
    tidx, term_pid, term_season = st["tidx"], st["term_pid"], st["term_season"]
    test_mask = (ev["season"] == 2025).to_numpy()
    G_t = st["G"] - (X[test_mask].T @ X[test_mask]).toarray()
    b_t = st["b"] - X[test_mask].T @ y[test_mask]
    beta_t = ridge_solve(G_t, b_t, st["lam"], st["n_fix"])
    del G_t, b_t
    st.pop("G"), st.pop("b")          # free the offense Gram before the defense fit
    term_map24 = np.array([tidx.get((p, 2024), -1) for p in term_pid])
    Xmap = X[test_mask].tocoo()
    remap = Xmap.col.copy()
    is_term = remap < st["n_terms"]
    ok = np.ones(len(remap), dtype=bool)
    ok[is_term] = term_map24[remap[is_term]] >= 0
    remap[is_term] = term_map24[remap[is_term]]
    Xmap = sparse.csr_matrix((Xmap.data[ok], (Xmap.row[ok], remap[ok])), shape=Xmap.shape)
    pred_rows = np.zeros(len(ev))
    pred_rows[test_mask] = Xmap @ beta_t
    sk_cols = X[:, :st["n_terms"]].tocsc()   # column slicing O(nnz_col) — CSR here cost hours
    pred60, act60 = [], []
    for pid in {int(p) for p, s in zip(term_pid, term_season) if s == 2025}:
        col25 = tidx[(pid, 2025)]
        col24 = tidx.get((pid, 2024))
        if col24 is None:
            continue
        on = np.asarray((sk_cols[:, col25] != 0).todense()).ravel() & test_mask
        n_on = int(on.sum())
        if n_on < 150 or st["cnt"][col24] < 150:
            continue
        pred60.append(60.0 * pred_rows[on].sum() / n_on)
        act60.append(60.0 * y[on].sum() / n_on)
    pc = corr(pred60, act60)
    gate_b = pc >= 0.50
    print(f"(b) YoY (fit≤2024 → 2025-26 via β-mapping) xG-for/60: r = {pc:.3f} "
          f"over {len(pred60)} skaters — {'PASS' if gate_b else 'FAIL'}")

    # ---- (c) sanity: 2025-26 forward ranks, ≥150-attempt floor ----
    s25_terms = []
    for pid in {int(p) for p, s in zip(term_pid, term_season) if s == 2025}:
        col = tidx[(pid, 2025)]
        if st["cnt"][col] >= 150 and pos_by_pid.get(pid) in ("C", "L", "R"):
            s25_terms.append((col, names.get(pid, str(pid))))
    ranked = sorted(s25_terms, key=lambda t: -st["beta"][t[0]])
    top10 = [nm for _, nm in ranked[:10]]
    elite_hits = sum(1 for nm in ELITE if nm in top10)
    mcd_rank = next((i for i, (_, nm) in enumerate(ranked, 1) if nm == "Connor McDavid"), None)
    gate_c1 = mcd_rank is not None and mcd_rank <= 8
    gate_c2 = elite_hits >= 4
    print(f"(c1) McDavid rank #{mcd_rank} (≤8, floor 150) — {'PASS' if gate_c1 else 'FAIL'}")
    print(f"(c2) elite in top-10: {elite_hits}/4 — {'PASS' if gate_c2 else 'FAIL'}")
    print("    top-10:", top10)

    st.pop("X")                        # free offense design before defense build
    dof = fit_side(ev, defend=True, label="def", reuse_lam=st["lam"])
    stab_def = dof["stab"]
    dof.pop("G"), dof.pop("b"), dof.pop("X")

    overall = gate_a and gate_b and gate_c1 and gate_c2
    out = {"season": "2010-2026 pooled (EV)", "response": response_tag}
    dtidx = dof["tidx"]
    players = []
    for i in range(st["n_terms"]):
        if st["cnt"][i] < 50:
            continue
        pid, sy = int(term_pid[i]), int(term_season[i])
        dcol = dtidx.get((pid, sy))
        dcoef = round(float(dof["beta"][dcol]), 5) if (dcol is not None and dof["cnt"][dcol] >= 50) else None
        players.append({"nhl_pid": pid, "season": f"{sy}-{str(sy + 1)[2:]}",
                        "name": names.get(pid, str(pid)), "pos": pos_by_pid.get(pid),
                        "off_xg_coef": round(float(st["beta"][i]), 5),
                        "def_xg_coef": dcoef,
                        "events": int(st["cnt"][i])})
    players.sort(key=lambda p: -p["off_xg_coef"])

    def clean(o):
        if isinstance(o, (np.bool_, bool)):
            return bool(o)
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            v = float(o)
            return v if math.isfinite(v) else None
        return str(o)

    doc = {**out,
           "model": {"lambda_off": st["lam"], "lambda_def": dof["lam"],
                     "attempts": len(ev), "terms": len(players)},
           "gates": {"stability_off": round(stab_off, 3), "stability_def": round(stab_def, 3),
                     "predictive": round(pc, 3),
                     "sanity": {"mcdavid_rank": mcd_rank, "elite_hits": elite_hits},
                     "pass": bool(overall)},
           "players": players}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rapm.json").write_text(json.dumps(doc, separators=(",", ":"), default=clean))
    print(f"rapm.json: {len(players)} player-seasons | §9 v6 verdict: {'PASS' if overall else 'FAIL'}")
    return 0 if overall else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
