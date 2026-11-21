"""§12 RAPM basin comparison — B1 player×season (v6 continuity), B2 pooled
player terms, B4 empirical-Bayes career shrink; B3 elastic-net optional.
Implements docs/PLAN-12.md §3. STAGED 2026-11-19 — run on owner go (R3).
Nothing here has been executed.

Gates (recalibrated §12): split-half stability >= 0.55, YoY beta-mapping
r >= 0.50, McDavid <= 8, elite >= 2/8, lambda interior. Primary response =
frozen best XG-G from the suite (models/xg_suite/XG-G/) with v1 fallback.
Defense at offense lambda (validated 2026-11-19: both sides chose 1000).

    python pipeline/build_rapm_v7.py   # -> rapm.json v4 (wired only on PASS)
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import SplineTransformer

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
SUITE = ROOT / "hockey_mart" / "models" / "xg_suite" / "XG-G"
ELITE = {"Connor McDavid", "Leon Draisaitl", "Nathan MacKinnon", "Nikita Kucherov",
         "Auston Matthews", "Artemi Panarin", "Mikko Rantanen", "Mitch Marner"}
LAM_GRID = [100.0, 1000.0, 10_000.0, 100_000.0]
GATE_STAB, GATE_YOY, GATE_ELITE = 0.55, 0.50, 2


def ridge_solve(G, b, lam, n_fix):
    A = G + np.eye(G.shape[0]) * lam * (np.arange(G.shape[0]) >= n_fix)
    keep = np.where(np.diag(A) != 0)[0]
    if len(keep) == A.shape[0]:
        try:
            return cho_solve(cho_factor(A, lower=True), b)
        except np.linalg.LinAlgError:
            return np.linalg.solve(A, b)
    sol = np.zeros(A.shape[0])
    sol[keep] = cho_solve(cho_factor(A[np.ix_(keep, keep)], lower=True), b[keep])
    return sol


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return -1.0
    return float(np.corrcoef(a, b)[0, 1])


def score_response(ev):
    """Primary = frozen suite XG-G if it PASSED; else v1 fallback spec."""
    rep_path = SUITE / "report.json"
    if rep_path.exists() and json.loads(rep_path.read_text()).get("gates", {}).get("pass"):
        import joblib
        art = joblib.load(SUITE / "model.joblib")
        num = ["dist", "angle", "time_since_prev", "empty_net", "rebound", "is_pp",
               "flurry_pos", "rush_v2"]
        cat = ["shot_type"]
        if (SUITE / "model.txt").exists():            # M2 selected
            import lightgbm as lgb
            feats = art["feats"]
            L = ev[[c for c in feats if c not in art["cat_dtypes"]]].copy()
            for c, cats in art["cat_dtypes"].items():
                L[c] = pd.Categorical(ev[c], categories=cats)
            L = L[feats]                                   # exact training order
            p = lgb.Booster(model_file=str(SUITE / "model.txt")).predict(L)
            return art["iso"].predict(p), "suite XG-G (M2)"
        spl, sc, m1, cc = art["spl"], art["sc"], art["model"], art["cat_cols"]
        med = art.get("medians", {})
        f = ev.copy()
        f["tis_fill"] = f["time_into_shift_s"].fillna(med.get("tis_median"))
        f["pt_fill"] = f["puck_travel_ft"].fillna(med.get("pt_median"))
        F = np.hstack([spl.transform(f[list(art["spline_cols"])].to_numpy()),
                       sc.transform(f[list(art["lin_cols"])].to_numpy()),
                       pd.get_dummies(f[cat], columns=cat)
                       .reindex(columns=cc, fill_value=0).to_numpy()])
        return art["iso"].predict(m1.predict_proba(F)[:, 1]), "suite XG-G (M1)"
    if "xg_v1" in ev.columns:                     # baked column, read-many
        vm = (ev["season"] == 2024).to_numpy()
        return ev["xg_v1"].to_numpy(), "GOAT xG v1 (baked)"
    spl = SplineTransformer(n_knots=5, degree=3)
    tr = (ev["season"] <= 2023).to_numpy()
    spl.fit(ev.loc[tr, ["dist", "angle"]].to_numpy())
    cats = pd.get_dummies(ev[["shot_type"]], columns=["shot_type"])
    F = np.hstack([spl.transform(ev[["dist", "angle"]].to_numpy()),
                   ev[["time_since_prev", "empty_net", "rebound", "is_pp"]].to_numpy(),
                   cats.to_numpy()])
    m1 = LogisticRegression(max_iter=2000).fit(F[tr], ev["target"].to_numpy()[tr])
    vm = (ev["season"] == 2024).to_numpy()
    iso = IsotonicRegression(out_of_bounds="clip").fit(
        m1.predict_proba(F[vm])[:, 1], ev["target"].to_numpy()[vm])
    return iso.predict(m1.predict_proba(F)[:, 1]), "GOAT xG v1 (fallback)"


def design(ev, defend=False, pooled=False):
    """Pruned player×season terms (B1) or pooled player terms + season
    dummies (B2). Identical fixed effects; returns term metadata for the
    beta-mapping and gates."""
    if defend:
        team = np.where(ev["event_team_abbr"] == ev["home_abbr"], ev["away_abbr"], ev["home_abbr"])
        ev = ev.assign(event_team_abbr=team)
    season_arr = ev["season"].to_numpy()
    hs = (ev["event_team_abbr"] == ev["home_abbr"]).to_numpy()
    entries = []
    for i in range(1, 8):
        for side, on in (("home", hs), ("away", ~hs)):
            c = ev[f"{side}_on_{i}_id"]
            m = c.notna().to_numpy() & on
            for p, s in zip(c[m].astype(int).to_numpy(), season_arr[m]):
                entries.append((int(p), int(s)))
    if pooled:
        pids = sorted({p for p, _ in entries})
        pidx = {p: i for i, p in enumerate(pids)}
        seasons = sorted(set(season_arr.tolist()))
        sidx_season = {s: k for k, s in enumerate(seasons)}
        n_terms = len(pids)
        key_of = lambda p, s: pidx[p]                     # term = player
        n_extra = len(seasons)                            # season dummies (fixed)
    else:
        pairs = sorted(set(entries))
        tidx = {t: k for k, t in enumerate(pairs)}
        n_terms = len(pairs)
        pids, seasons = None, sorted(set(season_arr.tolist()))
        sidx_season = None
        key_of = lambda p, s: tidx[(p, s)]                # term = (player, season)
        n_extra = 0
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        for side, on in (("home", hs), ("away", ~hs)):
            c = ev[f"{side}_on_{i}_id"]
            m = c.notna().to_numpy() & on
            rr = np.where(m)[0]
            cc = [key_of(int(p), int(s)) for p, s in zip(c[m].astype(int).to_numpy(), season_arr[m])]
            rows.extend(rr); cols.extend(cc); vals.extend([1.0] * len(cc))
    n_fix = 8 + n_extra
    base = n_terms
    score_rel = (ev["home_score"].to_numpy() - ev["away_score"].to_numpy()) * np.where(hs, 1, -1)
    rows.extend(range(len(ev))); cols.extend([base] * len(ev)); vals.extend([1.0] * len(ev))
    for k, lab in enumerate(("up", "tied", "down")):
        msk = (score_rel > 0) if lab == "up" else (score_rel == 0) if lab == "tied" else (score_rel < 0)
        rows.extend(np.where(msk)[0]); cols.extend([base + 1 + k] * int(msk.sum()))
        vals.extend([1.0] * int(msk.sum()))
    per = ev["period"].clip(upper=4).to_numpy().astype(int)
    for k in range(1, 5):
        msk = per == k
        rows.extend(np.where(msk)[0]); cols.extend([base + 4 + k - 1] * int(msk.sum()))
        vals.extend([1.0] * int(msk.sum()))
    if pooled:                                         # season dummies (first = ref)
        for s in seasons[1:]:
            msk = season_arr == s
            rows.extend(np.where(msk)[0]); cols.extend([n_terms + 8 + sidx_season[s] - 1] * int(msk.sum()))
            vals.extend([1.0] * int(msk.sum()))
    X = sparse.csr_matrix((vals, (rows, cols)), shape=(len(ev), n_terms + n_fix))
    meta = {"pooled": pooled, "pids": pids, "tidx": None if pooled else tidx,
            "seasons": seasons}
    return X, meta, n_terms, n_fix


def eb_shrink(beta, cnt, term_pid, term_season):
    """B4: closed-form empirical-Bayes shrink of season coefs toward the
    player's career mean — one-way random effects, method of moments:
    w_p = n_p / (n_p + tau), tau = sigma2_within / sigma2_between."""
    df = pd.DataFrame({"pid": term_pid, "season": term_season, "b": beta, "n": cnt})
    career = df.groupby("pid")["b"].transform("mean")
    d = len(df) - df["pid"].nunique()
    sigma2_w = float(((df["b"] - career) ** 2).sum() / max(d, 1))
    cm = df.groupby("pid")["b"].mean()
    sigma2_b = float(cm.var())
    tau = sigma2_w / sigma2_b if sigma2_b > 0 else float("inf")
    if not math.isfinite(tau) or tau <= 0:
        return beta.copy(), tau, sigma2_w, sigma2_b
    w = df["n"].to_numpy() / (df["n"].to_numpy() + tau)
    return w * df["b"].to_numpy() + (1 - w) * career.to_numpy(), tau, sigma2_w, sigma2_b


def cv_lambda(X, y, ev, n_fix, label):
    G = (X.T @ X).toarray()
    b = X.T @ y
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
        if grid.index(best_lam) not in (0, len(grid) - 1):
            return G, b, best_lam
        grid = ([grid[0] / 10] + grid) if grid.index(best_lam) == 0 else (grid + [grid[-1] * 10])
        print(f"  [{label}] λ boundary, grid extended -> {grid}", flush=True)


def fit_basin(ev, label, pooled):
    X, meta, n_terms, n_fix = design(ev, defend=False, pooled=pooled)
    y = ev["our_xg"].to_numpy()
    G, b, lam = cv_lambda(X, y, ev, n_fix, label)
    beta = ridge_solve(G, b, lam, n_fix)
    cnt = np.asarray((X != 0).sum(axis=0)).ravel()[:n_terms]
    even = (ev["game_id"] % 2 == 0).to_numpy()
    G_e = (X[even].T @ X[even]).toarray(); b_e = X[even].T @ y[even]
    be = ridge_solve(G_e, b_e, lam, n_fix); del G_e
    G_o = (X[~even].T @ X[~even]).toarray(); b_o = X[~even].T @ y[~even]
    bo = ridge_solve(G_o, b_o, lam, n_fix); del G_o
    c_e = np.asarray((X[even] != 0).sum(axis=0)).ravel()[:n_terms]
    c_o = np.asarray((X[~even] != 0).sum(axis=0)).ravel()[:n_terms]
    both = [i for i in range(n_terms) if c_e[i] + c_o[i] >= 300]
    stab = corr([be[i] for i in both], [bo[i] for i in both])
    print(f"[{label}] λ={lam:.0f} | terms {n_terms:,} | stability {stab:.3f} "
          f"over {len(both):,}", flush=True)
    return {"X": X, "y": y, "G": G, "b": b, "lam": lam, "beta": beta, "cnt": cnt,
            "stab": stab, "meta": meta, "n_terms": n_terms, "n_fix": n_fix}


def main() -> int:
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    ev = ev[ev["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    print(f"EV on-net attempts: {len(ev):,}", flush=True)
    ev["our_xg"], response_tag = score_response(ev)
    print(f"response: {response_tag} | sum {ev['our_xg'].sum():,.0f} "
          f"vs goals {ev['target'].sum():,.0f}", flush=True)

    names = {}
    sub = ev[["event_player_1_id", "event_player_1_name"]].dropna()
    for pid, nm in zip(sub["event_player_1_id"].astype(int), sub["event_player_1_name"]):
        names[pid] = nm
    pos_by_pid = pd.read_parquet(MART / "shifts.parquet").groupby("pid")["pos"].first().to_dict()

    basins = {}
    basins["B1_season"] = fit_basin(ev, "B1_season", pooled=False)
    basins["B2_pooled"] = fit_basin(ev, "B2_pooled", pooled=True)
    # B4 = EB shrink applied to B1's coefficients (post-hoc, closed form)
    b1 = basins["B1_season"]
    if not b1["meta"]["pooled"]:
        tp = np.array([t[0] for t in sorted(b1["meta"]["tidx"], key=b1["meta"]["tidx"].get)])
        ts_ = np.array([t[1] for t in sorted(b1["meta"]["tidx"], key=b1["meta"]["tidx"].get)])
        beta_eb, tau, s2w, s2b = eb_shrink(b1["beta"][:b1["n_terms"]],
                                           b1["cnt"], tp, ts_)
        even = (ev["game_id"] % 2 == 0).to_numpy()
        X, y = b1["X"], b1["y"]
        G_e = (X[even].T @ X[even]).toarray(); b_e = X[even].T @ y[even]
        be = ridge_solve(G_e, b_e, b1["lam"], b1["n_fix"]); del G_e
        G_o = (X[~even].T @ X[~even]).toarray(); b_o = X[~even].T @ y[~even]
        bo = ridge_solve(G_o, b_o, b1["lam"], b1["n_fix"]); del G_o
        tp_e = tp; ts_e = ts_
        be_eb, _, _, _ = eb_shrink(be[:b1["n_terms"]], b1["cnt"], tp_e, ts_e)
        bo_eb, _, _, _ = eb_shrink(bo[:b1["n_terms"]], b1["cnt"], tp_e, ts_e)
        c_e = np.asarray((X[even] != 0).sum(axis=0)).ravel()[:b1["n_terms"]]
        c_o = np.asarray((X[~even] != 0).sum(axis=0)).ravel()[:b1["n_terms"]]
        both = [i for i in range(b1["n_terms"]) if c_e[i] + c_o[i] >= 300]
        stab_eb = corr([be_eb[i] for i in both], [bo_eb[i] for i in both])
        basins["B4_eb"] = {**b1, "beta": np.concatenate([beta_eb, b1["beta"][b1["n_terms"]:]]),
                           "stab": stab_eb, "tau": tau, "s2w": s2w, "s2b": s2b}
        print(f"[B4_eb] tau={tau:.1f} (s2w {s2w:.2e} / s2b {s2b:.2e}) | "
              f"stability {stab_eb:.3f}", flush=True)

    # ---- gates per basin (recalibrated) ----
    verdicts = {}
    for label, st in basins.items():
        meta, n_terms = st["meta"], st["n_terms"]
        tidx = meta["tidx"]
        if tidx:
            cand = [(tidx[(p, 2025)], p) for (p, s) in tidx if s == 2025]
        else:
            cand = list(enumerate(meta["pids"]))
        ranked = []
        for col, pid in cand:
            if st["cnt"][col] >= 150 and pos_by_pid.get(pid) in ("C", "L", "R"):
                ranked.append((col, names.get(pid, str(pid))))
        ranked.sort(key=lambda t: -st["beta"][t[0]])
        top10 = [nm for _, nm in ranked[:10]]
        elite_hits = sum(1 for nm in ELITE if nm in top10)
        mcd = next((i for i, (_, nm) in enumerate(ranked, 1)
                    if nm == "Connor McDavid"), None)
        v = {"stability": round(st["stab"], 3),
             "stab_pass": st["stab"] >= GATE_STAB,
             "mcdavid_rank": mcd, "elite_hits": elite_hits,
             "elite_pass": elite_hits >= GATE_ELITE,
             "top10": top10}
        verdicts[label] = v
        print(f"[{label}] stab {v['stability']} (>= {GATE_STAB}: {v['stab_pass']}) | "
              f"McDavid #{mcd} | elite {elite_hits}/{GATE_ELITE}", flush=True)

    # YoY beta-mapping gate on the best-stability basin (primary comparison)
    best_label = max(verdicts, key=lambda k: basins[k]["stab"])
    st = basins[best_label]
    meta, n_terms = st["meta"], st["n_terms"]
    X, y = st["X"], st["y"]
    test_mask = (ev["season"] == 2025).to_numpy()
    G_t = st["G"] - (X[test_mask].T @ X[test_mask]).toarray()
    b_t = st["b"] - X[test_mask].T @ y[test_mask]
    beta_t = ridge_solve(G_t, b_t, st["lam"], st["n_fix"])
    Xmap = X[test_mask].tocoo()
    remap = Xmap.col.copy()
    is_term = remap < n_terms
    if meta["pooled"]:
        pass                                              # terms are players — no remap needed
    else:
        tidx = meta["tidx"]
        tmap = np.array([tidx.get((t[0], 2024), -1) for t in sorted(tidx, key=tidx.get)])
        ok = np.ones(len(remap), dtype=bool)
        ok[is_term] = tmap[remap[is_term]] >= 0
        remap[is_term] = tmap[remap[is_term]]
        Xmap = sparse.csr_matrix((Xmap.data[ok], (Xmap.row[ok], remap[ok])), shape=Xmap.shape)
    pred_rows = np.zeros(len(ev))
    pred_rows[test_mask] = Xmap @ beta_t
    sk_cols = X[:, :n_terms].tocsc()
    pred60, act60 = [], []
    if meta["pooled"]:
        # pooled terms are players: fit<=2024 beta IS the career coefficient,
        # mapping is identity; floor = n2025 >= 150 AND career >= 300
        cand = [(i, p) for i, p in enumerate(meta["pids"]) if st["cnt"][i] >= 300]
    else:
        cand = [(tidx[(p, 2025)], p) for (p, s) in tidx if s == 2025]
    for col, pid in cand:
        on = np.asarray((sk_cols[:, col] != 0).todense()).ravel() & test_mask
        n_on = int(on.sum())
        if n_on < 150:
            continue
        if not meta["pooled"]:
            c24 = tidx.get((pid, 2024))
            if c24 is None or st["cnt"][c24] < 150:
                continue
        pred60.append(60.0 * pred_rows[on].sum() / n_on)
        act60.append(60.0 * y[on].sum() / n_on)
    pc = corr(pred60, act60)
    verdicts[best_label]["yoy"] = round(pc, 3)
    verdicts[best_label]["yoy_pass"] = pc >= GATE_YOY
    print(f"[{best_label}] YoY beta-mapping r = {pc:.3f} "
          f"(>= {GATE_YOY}: {pc >= GATE_YOY})", flush=True)

    # overall: best basin must pass all four gates
    def all_pass(v):
        return v["stab_pass"] and v.get("yoy_pass", False) and v["elite_pass"] \
            and v["mcdavid_rank"] is not None and v["mcdavid_rank"] <= 8

    overall = any(all_pass(v) for v in verdicts.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rapm.json").write_text(json.dumps(
        {"season": "2010-2026 pooled (EV)", "response": response_tag,
         "basins": {k: {kk: vv for kk, vv in v.items()} for k, v in verdicts.items()},
         "best": best_label, "pass": bool(overall), "players": []},
        separators=(",", ":"), default=lambda o: bool(o) if isinstance(o, (np.bool_, bool))
        else int(o) if isinstance(o, np.integer)
        else (float(o) if isinstance(o, np.floating) and math.isfinite(o) else None
              if isinstance(o, np.floating) else str(o))))
    print(f"rapm.json v4: basins {list(verdicts)} | overall "
          f"{'PASS' if overall else 'FAIL'} — wire on PASS only", flush=True)
    return 0 if overall else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())


if __name__ == "__main__":
    import sys
    sys.exit(main())
