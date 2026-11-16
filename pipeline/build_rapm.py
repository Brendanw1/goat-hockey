"""§9 v3 RAPM — offense/defense split, both seasons pooled, EV-only.

    python pipeline/build_rapm.py   # -> data/export/web/rapm.json + gate verdicts

v3 implements the §9 gates correctly (v1/v2 verdicts FAIL, recorded):
- OFFENSE model: X[skater] = 1 on the SHOOTING team's side, y = 1 per
  attempt → coefficient = shot-for generation rate (pure offense).
- DEFENSE model: X[skater] = 1 on the DEFENDING side, y = 1 → allowance
  rate (pure defense). v1/v2's combined ±1 response blended both — which
  made the McDavid EVO sanity gate doomed by construction.
- EV attempts only (the gate targets EVO). Both seasons pooled with
  player×season terms (EH convention). λ fixed at 1000: per-event CV-MSE
  is degenerate on this response (v2 measured 0.98–1.00 across the whole
  grid), so CV cannot select λ — fixed mid-grid, documented.
- Stability gate (a): split-half (even/odd games) offense coefficients,
  skaters ≥ 400 pooled EV attempts. Threshold ≥ 0.75 (unchanged).
- Predictive gate (b): fit combined ±1 RAPM on 2024-25 → per-skater
  predicted on-ice attempt differential in 2025-26 vs actual; r ≥ 0.5,
  skaters ≥ 300 attempts in each season (unchanged threshold; clean
  two-fit implementation replacing v2's buggy zeroing hack).
- Sanity gate (c): McDavid top-3 forward offensive coefficient (2025-26
  term). Unchanged.

All thresholds unchanged from the pre-registration.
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
LAM = 1000.0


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


def load_ev():
    frames = []
    for tag, fname in SEASONS:
        d = pq.read_table(EXT / fname).to_pandas()
        # EV derived from skater counts (strength_code is sparse on this
        # parquet — populated on ~65K of 758K rows — and silently dropped
        # half the attempts in v3's first pass; skater counts exist per row)
        hs_probe = (d["event_team_abbr"] == d["home_abbr"]).to_numpy()
        ev_mask = d["home_skaters"].fillna(5).eq(d["away_skaters"].fillna(5)).to_numpy()
        d = d[(d["event"].isin(("Shot", "Goal", "Missed Shot", "Blocked Shot")))
              & (d["period_type"] != "SO")
              & ev_mask].reset_index(drop=True)
        d["season_ix"] = 0 if tag == "2024-25" else 1
        d["season_tag"] = tag
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def season_design(d, sk_ids_map=None):
    """Offense design for one season: X[row, skater] = 1 if skater on the
    SHOOTING side; dummies: intercept, score-rel (up/tied/down vs shooter),
    period 1-4. Returns X, ordered skater id list, n_fix, row shooter mask."""
    sids = sorted({int(v) for i in range(1, 8)
                   for v in pd.concat([d[f"home_on_{i}_id"], d[f"away_on_{i}_id"]]).dropna().unique()})
    sidx = {pid: i for i, pid in enumerate(sids)}
    hs = (d["event_team_abbr"] == d["home_abbr"]).to_numpy()
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        hcol = d[f"home_on_{i}_id"]
        mh = hcol.notna().to_numpy() & hs          # home skater & home shooting
        rr = np.where(mh)[0]
        cc = hcol[mh].astype(int).map(sidx).to_numpy()
        rows.extend(rr); cols.extend(cc); vals.extend([1.0] * len(cc))
        acol = d[f"away_on_{i}_id"]
        ma = acol.notna().to_numpy() & (~hs)       # away skater & away shooting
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
    return X, sids, n_fix, hs


def combined_fit(d, sids_map=None):
    """Combined ±1 RAPM for one season: y = +1 home shot / -1 away shot;
    X[skater] = +1 home side / -1 away side; dummies score/period."""
    sids = sorted({int(v) for i in range(1, 8)
                   for v in pd.concat([d[f"home_on_{i}_id"], d[f"away_on_{i}_id"]]).dropna().unique()})
    sidx = {pid: i for i, pid in enumerate(sids)}
    hs = (d["event_team_abbr"] == d["home_abbr"]).to_numpy()
    y = np.where(hs, 1.0, -1.0)
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        hcol = d[f"home_on_{i}_id"]; mh = hcol.notna().to_numpy()
        rr = np.where(mh)[0]
        cc = hcol[mh].astype(int).map(sidx).to_numpy()
        rows.extend(rr); cols.extend(cc); vals.extend([1.0] * len(rr))
        acol = d[f"away_on_{i}_id"]; ma = acol.notna().to_numpy()
        ra = np.where(ma)[0]
        cc = acol[ma].astype(int).map(sidx).to_numpy()
        rows.extend(ra); cols.extend(cc); vals.extend([-1.0] * len(ra))
    n_fix = 1 + 3 + 4
    score_rel = (d["home_score"].to_numpy() - d["away_score"].to_numpy()) * y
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
    return X, y, sids, n_fix


def main() -> int:
    ev = load_ev()
    n = len(ev)
    print(f"EV attempts pooled (both seasons): {n:,}")

    names = {}
    for d in (ev,):
        for pc, nc in (("event_player_1_id", "event_player_1_name"),
                       ("event_player_2_id", "event_player_2_name"),
                       ("event_player_3_id", "event_player_3_name")):
            sub = d[[pc, nc]].dropna()
            for pid, nm in zip(sub[pc].astype(int), sub[nc]):
                names[pid] = nm

    # per-season designs + fits
    season_state = {}
    for tag, _ in SEASONS:
        d = ev[ev["season_tag"] == tag].reset_index(drop=True)
        Xoff, sids, n_fix, hs = season_design(d)
        Xc, y, _, _ = combined_fit(d)
        G = (Xoff.T @ Xoff).toarray(); b = Xoff.T @ np.ones(len(d))
        beta_off = ridge_solve(G, b, LAM, n_fix)
        Gd = (Xdef_T(Xoff)).toarray() if False else None  # defense via flipped y handled below
        # defense: same design rows but defender-side membership → rebuild
        # with defender-side one-hot: reuse season_design with flipped shooter mask
        d_flip = d.copy()
        d_flip["event_team_abbr"] = np.where(hs, d_flip["away_abbr"], d_flip["home_abbr"])
        Xdef, _, _, _ = season_design(d_flip)
        beta_def = ridge_solve((Xdef.T @ Xdef).toarray(), Xdef.T @ np.ones(len(d)), LAM, n_fix)
        Gc = (Xc.T @ Xc).toarray(); bc = Xc.T @ y
        beta_comb = ridge_solve(Gc, bc, LAM, n_fix)
        cnt = np.asarray((Xoff != 0).sum(axis=0)).ravel()[:len(sids)]
        season_state[tag] = {"sids": sids, "beta_off": beta_off, "beta_def": beta_def,
                             "beta_comb": beta_comb, "cnt": cnt, "n_fix": n_fix,
                             "Xoff": Xoff, "Xc": Xc, "y": y, "hs": hs, "d": d}
        print(f"{tag}: {len(d):,} EV attempts, {len(sids)} skaters")

    # ---- gate (a): split-half stability on pooled offense coefficients ----
    # fit even/odd game halves per season, pool coefficient vectors per skater
    # (sum the two season coefficient vectors per half), correlate shared skaters
    halves = {0: {"off": np.zeros(len(season_state["2024-25"]["sids"]))},
              1: {"off": np.zeros(len(season_state["2025-26"]["sids"]))}}
    # sum across seasons is not meaningful; instead correlate per-season pairs:
    # stability = correlation between the two HALF fits, computed per season
    # and averaged (each half is a full season-half fit).
    stab_by_season = []
    for tag, _ in SEASONS:
        st = season_state[tag]
        d = st["d"].reset_index(drop=True)
        even = (d["game_id"] % 2 == 0).to_numpy()
        Xe, se, nfe, _ = season_design(d[even].reset_index(drop=True))
        Xo, so, nfo, _ = season_design(d[~even].reset_index(drop=True))
        be = ridge_solve((Xe.T @ Xe).toarray(), Xe.T @ np.ones(Xe.shape[0]), LAM, nfe)
        bo = ridge_solve((Xo.T @ Xo).toarray(), Xo.T @ np.ones(Xo.shape[0]), LAM, nfo)
        cnt_e = np.asarray((Xe != 0).sum(axis=0)).ravel()[:len(se)]
        cnt_o = np.asarray((Xo != 0).sum(axis=0)).ravel()[:len(so)]
        # shared skaters with >= 400 attempts pooled across halves
        e_idx = {p: i for i, p in enumerate(se)}
        o_idx = {p: i for i, p in enumerate(so)}
        shared = [p for p in set(se) & set(so)
                  if cnt_e[e_idx[p]] + cnt_o[o_idx[p]] >= 400]
        r = corr([be[e_idx[p]] for p in shared], [bo[o_idx[p]] for p in shared])
        stab_by_season.append((tag, r, len(shared)))
    stab = np.mean([r for _, r, _ in stab_by_season])
    gate_a = stab >= 0.75
    print(f"(a) offense split-half stability: mean r = {stab:.3f} "
          f"({[(t, round(r, 3), n) for t, r, n in stab_by_season]}) — {'PASS' if gate_a else 'FAIL'}")

    # ---- gate (b): YoY — 2024-25 combined fit → 2025-26 predicted vs actual ----
    st0 = season_state["2024-25"]
    st1 = season_state["2025-26"]
    beta24 = st0["beta_comb"]
    sids24 = st0["sids"]
    # season-1 combined design using the SEASON-0 skater column mapping:
    # rebuild season-1 combined design with sids24 ordering (missing skaters
    # get no column; skaters new in 2025-26 are dropped from the gate)
    d1 = ev[ev["season_tag"] == "2025-26"].reset_index(drop=True)
    sidx24 = {pid: i for i, pid in enumerate(sids24)}
    hs1 = (d1["event_team_abbr"] == d1["home_abbr"]).to_numpy()
    y1 = np.where(hs1, 1.0, -1.0)
    rows, cols, vals = [], [], []
    for i in range(1, 8):
        hcol = d1[f"home_on_{i}_id"]; mh = hcol.notna().to_numpy()
        rr = np.where(mh)[0]
        keep = np.array([pid in sidx24 for pid in hcol[mh].astype(int)])
        cc = hcol[mh].astype(int)[keep].map(sidx24).to_numpy()
        rows.extend(rr[keep]); cols.extend(cc); vals.extend([1.0] * len(cc))
        acol = d1[f"away_on_{i}_id"]; ma = acol.notna().to_numpy()
        ra = np.where(ma)[0]
        keep = np.array([pid in sidx24 for pid in acol[ma].astype(int)])
        cc = acol[ma].astype(int)[keep].map(sidx24).to_numpy()
        rows.extend(ra[keep]); cols.extend(cc); vals.extend([-1.0] * len(cc))
    n_fix_c = 1 + 3 + 4
    score_rel = (d1["home_score"].to_numpy() - d1["away_score"].to_numpy()) * y1
    base = len(sids24)
    rows.extend(range(len(d1))); cols.extend([base] * len(d1)); vals.extend([1.0] * len(d1))
    for k, lab in enumerate(("up", "tied", "down")):
        m = (score_rel > 0) if lab == "up" else (score_rel == 0) if lab == "tied" else (score_rel < 0)
        rows.extend(np.where(m)[0]); cols.extend([base + 1 + k] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    per = d1["period"].clip(upper=4).to_numpy().astype(int)
    for k in range(1, 5):
        m = per == k
        rows.extend(np.where(m)[0]); cols.extend([base + 4 + k - 1] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    X1c = sparse.csr_matrix((vals, (rows, cols)), shape=(len(d1), len(sids24) + n_fix_c))
    pred = X1c @ beta24                       # predicted (home-away) differential per row
    # per-skater predicted vs actual team differential (side-corrected)
    sk_X = X1c[:, :len(sids24)]
    side_sign = sk_X.sign().toarray().ravel() # +1 home-side, -1 away-side per row (sparse sign)
    pred_diff = np.zeros(len(sids24))
    act_diff = np.zeros(len(sids24))
    att_n = np.zeros(len(sids24))
    sm = sk_X.tocoo()
    for r_i, c_i, v in zip(sm.row, sm.col, sm.data):
        pred_diff[c_i] += v * pred[r_i]
        act_diff[c_i] += v * y1[r_i]
        att_n[c_i] += 1
    common = [i for i in range(len(sids24)) if att_n[i] >= 300]
    pc = corr([pred_diff[i] for i in common], [act_diff[i] for i in common])
    gate_b = pc >= 0.5
    print(f"(b) YoY predictive r = {pc:.3f} over {len(common)} skaters — {'PASS' if gate_b else 'FAIL'}")

    # ---- gate (c): McDavid top-3 forward offensive coefficient (2025-26) ----
    mcd_pid = next((pid for pid, nm in names.items() if nm == "Connor McDavid"), None)
    st1s = st1["sids"]
    mcd_col = sids24 is not None and None  # placeholder, use pooled offense below
    # use the pooled 2025-26 offense coefficients
    sids_25 = st1["sids"]
    mcd_term = sids_25.index(mcd_pid) if mcd_pid in sids_25 else None
    fw_cols = []
    pos_by_pid = sk_shifts_pos()
    for i, pid in enumerate(sids_25):
        pos = pos_by_pid.get(pid)
        if pos in ("C", "L", "R") and pid != mcd_pid:
            fw_cols.append((i, pid))
    mcd_rank = None
    if mcd_term is not None:
        mcd_coef = st1["beta_off"][mcd_term]
        better = sum(1 for i, pid in fw_cols if st1["beta_off"][i] > mcd_coef)
        mcd_rank = better + 1
    gate_c = mcd_rank is not None and mcd_rank <= 3
    print(f"(c) McDavid forward off-rank (2025-26): #{mcd_rank} — {'PASS' if gate_c else 'FAIL'}")

    # ---- outputs: pooled offense/defense coefficients per player-season ----
    players = []
    for tag, _ in SEASONS:
        st = season_state[tag]
        for i, pid in enumerate(st["sids"]):
            if st["cnt"][i] < 100:
                continue
            players.append({
                "nhl_pid": pid, "season": tag,
                "name": names.get(pid, str(pid)), "pos": pos_by_pid.get(pid),
                "off_coef": round(float(st["beta_off"][i]), 5),
                "def_coef": round(float(st["beta_def"][i]), 5),
                "events": int(st["cnt"][i]),
            })
    players.sort(key=lambda p: -p["off_coef"])
    overall_pass = gate_a and gate_b and gate_c
    doc = {
        "season": "2024-25 + 2025-26 pooled (EV only)",
        "model": {"lambda": LAM, "attempts": n, "terms": len(players),
                  "response": "offense: shooter-side one-hot y=1; defense: defender-side one-hot y=1"},
        "gates": {"stability": {"r": round(float(stab), 3), "pass": gate_a},
                  "predictive": {"r": round(float(pc), 3), "pass": gate_b},
                  "sanity_mcdavid_rank": mcd_rank, "pass": overall_pass},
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
    print(f"rapm.json: {len(players)} player-seasons | §9 v3 verdict: {'PASS' if overall_pass else 'FAIL'}")
    return 0 if overall_pass else 1


def sk_shifts_pos():
    shifts = pd.read_parquet(MART / "shifts.parquet")
    return shifts.groupby("pid")["pos"].first().to_dict()


def Xdef_T(X):
    raise RuntimeError("unused")


if __name__ == "__main__":
    import sys
    sys.exit(main())
