"""§9 v4 RAPM — xG-response offense/defense models (pre-registered).

    python pipeline/build_rapm.py   # -> data/export/web/rapm.json + gate verdicts

Rows = EV attempts with an external-model xG value (on-net shots + goals;
missed/blocked have no xg and are excluded). Response y = xg (continuous).
Two fits: OFFENSE (X = 1 on shooter side), DEFENSE (X = 1 on defender side).
Both seasons pooled, player×season terms. λ by 5-fold CV (the xg response
carries real per-attempt signal, so CV-MSE is informative — unlike v2/v3's
constant/±1 responses).

Gates (§9 v4, pre-registered — see RESULTS-HOCKEY):
(a) stability ≥ 0.75 (≥ 300 xg-attempts pooled);
(b) YoY: 2024-25 fit → 2025-26 per-skater on-ice xG-for per 60 vs actual,
    r ≥ 0.50 (≥ 150 xg-attempts each season);
(c1) McDavid top-8 forward offensive coefficient;
(c2) ≥ 4 of the pre-declared elite set in the top-10 forwards.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import sparse

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"
MART = ROOT / "hockey_mart" / "data" / "mart"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
SEASONS = (("2024-25", "play_by_play_2025.parquet"), ("2025-26", "play_by_play_2026.parquet"))
ELITE = {"Connor McDavid", "Leon Draisaitl", "Nathan MacKinnon", "Nikita Kucherov",
         "Auston Matthews", "Artemi Panarin", "Mikko Rantanen", "Mitch Marner"}


def ridge_solve(G, b, lam, n_fix):
    reg = np.eye(G.shape[0]) * lam
    reg[:n_fix, :n_fix] = 0.0
    A = G + reg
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


def load_xg():
    frames = []
    for tag, fname in SEASONS:
        d = pq.read_table(EXT / fname).to_pandas()
        # EV attempts with an external xg value (on-net shots + goals only)
        d = d[(d["event"].isin(("Shot", "Goal")))
              & (d["period_type"] != "SO")
              & (d["home_skaters"].fillna(5) == d["away_skaters"].fillna(5))
              & d["xg"].notna()].reset_index(drop=True)
        d["season_ix"] = 0 if tag == "2024-25" else 1
        d["season_tag"] = tag
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def season_design(d):
    """OFFENSE design: X[row, skater] = 1 if skater on the SHOOTING side;
    y = xg. Dummies: intercept, score-rel (up/tied/down vs shooter), period."""
    sids = sorted({int(v) for i in range(1, 8)
                   for v in pd.concat([d[f"home_on_{i}_id"], d[f"away_on_{i}_id"]]).dropna().unique()})
    sidx = {pid: i for i, pid in enumerate(sids)}
    hs = (d["event_team_abbr"] == d["home_abbr"]).to_numpy()
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        hcol = d[f"home_on_{i}_id"]
        mh = hcol.notna().to_numpy() & hs
        rr = np.where(mh)[0]
        cc = hcol[mh].astype(int).map(sidx).to_numpy()
        rows.extend(rr); cols.extend(cc); vals.extend([1.0] * len(cc))
        acol = d[f"away_on_{i}_id"]
        ma = acol.notna().to_numpy() & (~hs)
        ra = np.where(ma)[0]
        cc = acol[ma].astype(int).map(sidx).to_numpy()
        rows.extend(ra); cols.extend(cc); vals.extend([1.0] * len(cc))
    n_fix = 1 + 3 + 4
    score_rel = (d["home_score"].to_numpy() - d["away_score"].to_numpy()) * np.where(hs, 1, -1)
    base = len(sids)
    rows.extend(range(len(d))); cols.extend([base] * len(d)); vals.extend([1.0] * len(d))
    for k, lab in enumerate(("up", "tied", "down")):
        m = (score_rel > 0) if lab == "up" else (score_rel == 0) if lab == "tied" else (score_rel < 0)
        rows.extend(np.where(m)[0]); cols.extend([base + 1 + k] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    per = d["period"].clip(upper=4).to_numpy().astype(int)
    for k in range(1, 5):
        m = per == k
        rows.extend(np.where(m)[0]); cols.extend([base + 4 + k - 1] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    X = sparse.csr_matrix((vals, (rows, cols)), shape=(len(d), len(sids) + n_fix))
    y = d["xg"].to_numpy()
    return X, y, sids, n_fix, hs


def defense_design(d):
    """DEFENSE design: 1 on the DEFENDING side (event_team_abbr is the
    shooting team in this dataset, so defender side = the other team)."""
    d = d.copy()
    d["event_team_abbr"] = d.apply(
        lambda r: r["away_abbr"] if r["event_team_abbr"] == r["home_abbr"] else r["home_abbr"], axis=1)
    X, y, sids, n_fix, hs = season_design(d)
    return X, y, sids, n_fix, hs


def main() -> int:
    ev = load_xg()
    n = len(ev)
    print(f"EV xg-attempts pooled: {n:,}")

    names = {}
    for d in (ev,):
        for pc, nc in (("event_player_1_id", "event_player_1_name"),
                       ("event_player_2_id", "event_player_2_name"),
                       ("event_player_3_id", "event_player_3_name")):
            sub = d[[pc, nc]].dropna()
            for pid, nm in zip(sub[pc].astype(int), sub[nc]):
                names[pid] = nm

    season_state = {}
    for tag, _ in SEASONS:
        d = ev[ev["season_tag"] == tag].reset_index(drop=True)
        Xo, yo, sids, n_fix, hs = season_design(d)
        G = (Xo.T @ Xo).toarray(); b = Xo.T @ yo
        lam_grid = [0.3, 1.0, 3.0, 10.0, 30.0, 100.0]
        folds = np.array_split(np.random.default_rng(9).permutation(len(d)), 5)
        best_lam, best_mse = None, math.inf
        for lam in lam_grid:
            mse = 0.0
            for f in folds:
                fm = np.zeros(len(d), dtype=bool); fm[f] = True
                Gf = G - (Xo[fm].T @ Xo[fm]).toarray()
                bf = b - Xo[fm].T @ yo[fm]
                beta = ridge_solve(Gf, bf, lam, n_fix)
                pred = Xo[fm] @ beta
                mse += float(((pred - yo[fm]) ** 2).sum())
            mse /= len(d)
            print(f"  [{tag}] λ={lam:>6.1f} CV MSE={mse:.6f}", flush=True)
            if mse < best_mse:
                best_mse, best_lam = mse, lam
        beta_off = ridge_solve(G, b, best_lam, n_fix)
        Xd, yd, _, _, _ = defense_design(d)
        Gd = (Xd.T @ Xd).toarray(); bd = Xd.T @ yd
        beta_def = ridge_solve(Gd, bd, best_lam, n_fix)
        cnt = np.asarray((Xo != 0).sum(axis=0)).ravel()[:len(sids)]
        season_state[tag] = {"sids": sids, "beta_off": beta_off, "beta_def": beta_def,
                             "cnt": cnt, "n_fix": n_fix, "Xo": Xo, "yo": yo,
                             "best_lam": best_lam, "d": d}
        print(f"{tag}: {len(d):,} xg-attempts, {len(sids)} skaters, λ={best_lam}")

    # ---- (a) split-half stability on pooled offense coefficients ----
    stabs = []
    for tag, _ in SEASONS:
        st = season_state[tag]
        d = st["d"].reset_index(drop=True)
        even = (d["game_id"] % 2 == 0).to_numpy()
        G_e = (st["Xo"][even].T @ st["Xo"][even]).toarray()
        b_e = st["Xo"][even].T @ st["yo"][even]
        G_o = (st["Xo"][~even].T @ st["Xo"][~even]).toarray()
        b_o = st["Xo"][~even].T @ st["yo"][~even]
        be = ridge_solve(G_e, b_e, st["best_lam"], st["n_fix"])
        bo = ridge_solve(G_o, b_o, st["best_lam"], st["n_fix"])
        cnt_e = np.asarray((st["Xo"][even] != 0).sum(axis=0)).ravel()[:len(st["sids"])]
        cnt_o = np.asarray((st["Xo"][~even] != 0).sum(axis=0)).ravel()[:len(st["sids"])]
        eidx = {p: i for i, p in enumerate(st["sids"])}
        shared = [p for p in st["sids"] if cnt_e[eidx[p]] + cnt_o[eidx[p]] >= 300]
        stabs.append((tag, corr([be[eidx[p]] for p in shared], [bo[eidx[p]] for p in shared]), len(shared)))
    stab = float(np.mean([r for _, r, _ in stabs]))
    gate_a = stab >= 0.75
    print(f"(a) xG-offense split-half stability: mean r = {stab:.3f} "
          f"({[(t, round(r, 3), n) for t, r, n in stabs]}) — {'PASS' if gate_a else 'FAIL'}")

    # ---- (b) YoY: 2024-25 fit → 2025-26 on-ice xG-for per 60 vs actual ----
    st0, st1 = season_state["2024-25"], season_state["2025-26"]
    beta24 = st0["beta_off"]
    sids24 = {p: i for i, p in enumerate(st0["sids"])}
    d1 = st1["d"].reset_index(drop=True)
    hs1 = (d1["event_team_abbr"] == d1["home_abbr"]).to_numpy()
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        hcol = d1[f"home_on_{i}_id"]; mh = hcol.notna().to_numpy() & hs1
        rr = np.where(mh)[0]
        cc = [sids24.get(int(v), -1) for v in hcol[mh].astype(int)]
        for ri, ci in zip(rr, cc):
            if ci >= 0:
                rows.append(ri); cols.append(ci); vals.append(1.0)
        acol = d1[f"away_on_{i}_id"]; ma = acol.notna().to_numpy() & (~hs1)
        ra = np.where(ma)[0]
        cc = [sids24.get(int(v), -1) for v in acol[ma].astype(int)]
        for ri, ci in zip(ra, cc):
            if ci >= 0:
                rows.append(ri); cols.append(ci); vals.append(1.0)
    Xpred = sparse.csr_matrix((vals, (rows, cols)), shape=(len(d1), len(st0["sids"])))
    pred_rows = Xpred @ beta24[:len(st0["sids"])][:len(st0["sids"])]                     # predicted per-row xG from 2024-25 β
    X1_own = st1["Xo"]                             # shooter-side design, season 1
    y1 = st1["yo"]
    sidx1 = {p: i for i, p in enumerate(st1["sids"])}
    pred_xgf60, act_xgf60 = [], []
    for p in st1["sids"]:
        col0 = sids24.get(p)
        if col0 is None:
            continue                               # skater not in 2024-25 data
        col1 = sidx1[p]
        on_mask = np.asarray((X1_own[:, col1] != 0).todense()).ravel()
        n_on = int(on_mask.sum())
        if n_on < 150:                             # gate: ≥ 150 xg-attempts each season
            continue
        act_xgf60.append(60.0 * y1[on_mask].sum() / n_on * 100.0)
        pred_xgf60.append(60.0 * pred_rows[on_mask].sum() / n_on * 100.0)
    pc = corr(pred_xgf60, act_xgf60)
    gate_b = pc >= 0.50
    print(f"(b) YoY xG-for per 60: r = {pc:.3f} over {len(pred_xgf60)} skaters — {'PASS' if gate_b else 'FAIL'}")

    # ---- (c1)+(c2) sanity ----
    pos_by_pid = pd.read_parquet(MART / "shifts.parquet").groupby("pid")["pos"].first().to_dict()
    fw = []
    for i, p in enumerate(st1["sids"]):
        pos = pos_by_pid.get(p)
        if pos in ("C", "L", "R"):
            fw.append((i, names.get(p, str(p))))
    fw_sorted = sorted(fw, key=lambda t: -st1["beta_off"][t[0]])
    top10_names = [nm for _, nm in fw_sorted[:10]]
    elite_hits = sum(1 for nm in ELITE if nm in top10_names)
    mcd_rank = next((i for i, (ci, nm) in enumerate(fw_sorted, 1) if nm == "Connor McDavid"), None)
    gate_c1 = mcd_rank is not None and mcd_rank <= 8
    gate_c2 = elite_hits >= 4
    gate_c = gate_c1 and gate_c2
    print(f"(c1) McDavid forward rank: #{mcd_rank} (gate ≤ 8) — {'PASS' if gate_c1 else 'FAIL'}")
    print(f"(c2) elite presence: {elite_hits}/4 required in top-10 — {'PASS' if gate_c2 else 'FAIL'}")
    print(f"    top-10 forwards: {top10_names}")

    # outputs
    players = []
    for tag, _ in SEASONS:
        st = season_state[tag]
        for i, pid in enumerate(st["sids"]):
            if st["cnt"][i] < 50:
                continue
            players.append({
                "nhl_pid": pid, "season": tag,
                "name": names.get(pid, str(pid)), "pos": pos_by_pid.get(pid),
                "off_xg_coef": round(float(st["beta_off"][i]), 5),
                "def_xg_coef": round(float(st["beta_def"][i]), 5),
                "events": int(st["cnt"][i]),
            })
    players.sort(key=lambda p: -p["off_xg_coef"])
    overall = gate_a and gate_b and gate_c
    doc = {
        "season": "2024-25 + 2025-26 pooled (EV, xg-present attempts)",
        "model": {"lambda": st1["best_lam"], "attempts": n, "terms": len(players),
                  "response": "xG per attempt (external model, attributed: fastRhockey/hockeyR)",
                  "design": "offense: shooter-side one-hot; defense: defender-side one-hot"},
        "gates": {"stability": {"r": round(stab, 3), "pass": bool(gate_a)},
                  "predictive": {"r": round(pc, 3), "pass": bool(gate_b)},
                  "sanity": {"mcdavid_rank": mcd_rank, "elite_hits": elite_hits, "pass": bool(gate_c)},
                  "pass": bool(overall)},
        "players": players,
    }

    import json as _j

    def _clean(o):
        if isinstance(o, np.bool_):
            return bool(o)
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return float(o)
        raise TypeError(f"{type(o)}")

    (OUT / "rapm.json").write_text(_j.dumps(doc, separators=(",", ":"), default=_clean))
    print(f"rapm.json: {len(players)} player-seasons | §9 v4 verdict: {'PASS' if overall else 'FAIL'}")
    return 0 if overall else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
