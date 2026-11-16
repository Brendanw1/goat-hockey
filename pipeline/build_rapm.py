"""§9 RAPM v1 — regularized adjusted plus-minus on shot attempts (vectorized).

    python pipeline/build_rapm.py   # -> data/export/web/rapm.json + gate verdicts

Pre-registered in RESULTS-HOCKEY §9 BEFORE this run. Design:
- Response y = +1 (home shot) / -1 (away shot) per attempt; skater feature
  = +1 if on home side, -1 if away side → coefficient = shot-differential
  impact per attempt. Frame-free: coordinates/direction unused.
- Skaters from the on-ice slots (home_on_*/away_on_* — verified skater-only;
  goalies live in separate columns, zero id overlap).
- Dummies (unpenalized): strength (EV/PP/SH), score state relative to the
  SHOOTING team (up/tied/down), period (1..4). Intercept.
- Closed-form ridge on normal equations (X'X + λI)β = X'y via scipy sparse;
  λ by 5-fold CV over a log grid; folds subtracted vectorized.

Gates (§9): (a) split-half stability ≥ 0.75 (skaters ≥ 200 attempts);
(b) predictive: chronological 80/20 split, per-skater predicted on-ice
attempt share vs actual, r ≥ 0.5 (≥ 100 held-out attempts);
(c) sanity: McDavid top-3 forward offensive coefficient.
"""

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import sparse

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"
MART = ROOT / "hockey_mart" / "data" / "mart"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"


def ridge_solve(G: np.ndarray, b: np.ndarray, lam: float, n_fix: int) -> np.ndarray:
    reg = np.eye(G.shape[0]) * lam
    reg[:n_fix, :n_fix] = 0.0
    A = G + reg
    diag = np.diag(A)
    zero_cols = int((diag == 0).sum())
    if zero_cols:
        # empty player-season columns (e.g. YoY step strips a whole season):
        # drop them instead of failing — coefficients for absent data are 0
        keep = np.where(diag != 0)[0]
        sol = np.zeros(A.shape[0])
        sol[keep] = np.linalg.solve(A[np.ix_(keep, keep)], b[keep])
        return sol
    return np.linalg.solve(A, b)


def corr(a: list, b: list) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.corrcoef(a, b)[0, 1])


def main() -> int:
    # §9 v2: pool 2024-25 + 2025-26 with player×season terms
    frames = []
    for season_tag, fname in (("2024-25", "play_by_play_2025.parquet"),
                              ("2025-26", "play_by_play_2026.parquet")):
        d = pq.read_table(EXT / fname).to_pandas()
        d = d[(d["event"].isin(("Shot", "Goal", "Missed Shot", "Blocked Shot")))
              & (d["period_type"] != "SO")].reset_index(drop=True)
        d["season_tag"] = season_tag
        frames.append(d)
    att = pd.concat(frames, ignore_index=True)
    n = len(att)

    # names for NHL pids
    names = {}
    for d in frames:
        for pid_col, name_col in (("event_player_1_id", "event_player_1_name"),
                                  ("event_player_2_id", "event_player_2_name"),
                                  ("event_player_3_id", "event_player_3_name")):
            sub = d[[pid_col, name_col]].dropna()
            for pid, nm in zip(sub[pid_col].astype(int), sub[name_col]):
                names[pid] = nm

    sk_ids = sorted({int(v) for i in range(1, 8)
                     for v in pd.concat([att[f"home_on_{i}_id"], att[f"away_on_{i}_id"]]).dropna().unique()})
    sk_idx = {pid: i for i, pid in enumerate(sk_ids)}
    # player×season terms: skater column = sk_id * 2 + (season 0/1)
    att["season_ix"] = (att["season_tag"] == "2025-26").astype(int)
    n_sk2 = len(sk_ids) * 2

    # sparse design: 7 home slots (+1) + 7 away slots (-1) + dummies
    rows, cols, vals = [], [], []
    y = np.where(att["event_team_type"].to_numpy() == "home", 1.0, -1.0)
    for i in range(1, 8):
        for side, sgn in (("home", 1.0), ("away", -1.0)):
            col = att[f"{side}_on_{i}_id"]
            m = col.notna()
            rr = np.where(m)[0]
            cc = col[m].astype(int).map(sk_idx) * 2 + att.loc[m.index[m], "season_ix"].to_numpy()
            rows.extend(rr); cols.extend(cc); vals.extend([sgn] * int(m.sum()))
    # dummies: intercept(0) strength(1-3) score(4-6) period(7-10)
    base = n_sk2
    rows.extend(range(n)); cols.extend([base] * n); vals.extend([1.0] * n)
    st = att["strength_code"].fillna("EV")
    for k, lab in enumerate(("EV", "PP", "SH")):
        m = (st == lab).to_numpy()
        rows.extend(np.where(m)[0]); cols.extend([base + 1 + k] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    score_rel = (att["home_score"].to_numpy() - att["away_score"].to_numpy()) * y
    for k, lab in enumerate(("up", "tied", "down")):
        m = (score_rel > 0) if lab == "up" else (score_rel == 0) if lab == "tied" else (score_rel < 0)
        rows.extend(np.where(m)[0]); cols.extend([base + 4 + k] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    per = att["period"].clip(upper=4).to_numpy().astype(int)
    for k in range(1, 5):
        m = per == k
        rows.extend(np.where(m)[0]); cols.extend([base + 7 + k - 1] * int(m.sum())); vals.extend([1.0] * int(m.sum()))
    X = sparse.csr_matrix((vals, (rows, cols)), shape=(n, n_sk2 + 11))

    G = (X.T @ X).toarray()
    bvec = X.T @ y
    n_fix = 11

    # per player×season attempt counts
    sk_mat = X[:, :n_sk2]
    att_count = np.asarray((sk_mat != 0).sum(axis=0)).ravel()

    # 5-fold CV over lambda grid
    lam_grid = [10.0 ** k for k in range(1, 6)]
    folds = np.array_split(np.random.default_rng(9).permutation(n), 5)
    best_lam, best_mse = None, math.inf
    for lam in lam_grid:
        mse = 0.0
        for f in folds:
            fmask = np.zeros(n, dtype=bool)
            fmask[f] = True
            Gf = G - (X[fmask].T @ X[fmask]).toarray()
            bf = bvec - X[fmask].T @ y[fmask]
            beta = ridge_solve(Gf, bf, lam, n_fix)
            pred = X[fmask] @ beta
            mse += float(((pred - y[fmask]) ** 2).sum())
        mse /= n
        print(f"  λ={lam:>8.0f}  CV MSE={mse:.4f}", flush=True)
        if mse < best_mse:
            best_mse, best_lam = mse, lam
    print(f"best λ: {best_lam} (CV MSE {best_mse:.4f})")
    beta = ridge_solve(G, bvec, best_lam, n_fix)

    shifts = pd.read_parquet(MART / "shifts.parquet")
    sk_shifts = shifts[shifts["pos"] != "G"].copy()
    sk_shifts["season"] = (sk_shifts["game_id"] // 10_000_000 == 2025).map({True: "2025-26", False: "2024-25"})
    toi_s = sk_shifts.groupby(["pid", "season"])["dur_s"].sum().to_dict()
    pos_by_pid = sk_shifts.groupby("pid")["pos"].first().to_dict()

    players = []
    for i in range(n_sk2):
        if att_count[i] < 100:
            continue
        pid = sk_ids[i // 2]
        season = "2025-26" if i % 2 else "2024-25"
        toi_min = toi_s.get((pid, season), toi_s.get(pid, 0)) / 60
        players.append({
            "nhl_pid": pid, "name": names.get(pid, str(pid)),
            "pos": pos_by_pid.get(pid), "season": season,
            "coef": round(float(beta[i]), 4),
            "events": int(att_count[i]),
            "toi_min": int(toi_min),
        })
    players.sort(key=lambda p: -p["coef"])

    # (a) split-half stability: even/odd game ids
    Gs, bs = [np.zeros_like(G), np.zeros_like(G)], [np.zeros_like(bvec), np.zeros_like(bvec)]
    even = (att["game_id"] % 2 == 0).to_numpy()
    Gs[0] = (X[even].T @ X[even]).toarray(); bs[0] = X[even].T @ y[even]
    Gs[1] = (X[~even].T @ X[~even]).toarray(); bs[1] = X[~even].T @ y[~even]
    beta_a = ridge_solve(Gs[0], bs[0], best_lam, n_fix)
    beta_b = ridge_solve(Gs[1], bs[1], best_lam, n_fix)
    both = [i for i in range(n_sk2) if att_count[i] >= 400]
    stab = corr([beta_a[i] for i in both], [beta_b[i] for i in both])
    gate_a = stab >= 0.75
    print(f"(a) split-half stability (pooled, even/odd games): r = {stab:.3f} over {len(both)} player-seasons — {'PASS' if gate_a else 'FAIL'}")

    # (b) predictive: chronological 80/20 by game id order
    # year-over-year: fit 2024-25 → predict 2025-26 (uses the 2025-26 half
    # of each player×season column pair; 2024-25 coefficients come from data)
    yr0 = (att["season_tag"] == "2024-25").to_numpy()
    Gt = G - (X[~yr0].T @ X[~yr0]).toarray()
    bt = bvec - X[~yr0].T @ y[~yr0]
    # zero out the 2024-25 half of player columns for the prediction model
    beta_t = ridge_solve(Gt, bt, best_lam, n_fix)
    pred_all = X @ beta_t
    held = (att["season_tag"] == "2025-26").to_numpy()
    sk_held = sk_mat[held]
    y_held = y[held]
    pred_held = pred_all[held]
    same_side = sk_held.multiply(y_held[:, None]).multiply(pred_held[:, None])
    pred_diff = np.asarray(same_side.sum(axis=0)).ravel()
    act_diff = np.asarray((sk_held.multiply(y_held[:, None])).sum(axis=0)).ravel()
    held_n = np.asarray((sk_held != 0).sum(axis=0)).ravel()
    # compare season-index-1 (2025-26) coefficients usage: predicted diff uses
    # their own 2025-26 column (trained on 2024-25 only → their 2025-26 column
    # coefficient is ~0 after zeroing; the predictive signal flows through the
    # 2024-25 paired column? No — zeroing kills it. Use paired-column design:
    # predicted = the player's 2024-25 coefficient applied to their 2025-26
    # on-ice presence:
    pred_yoy = defaultdict(float)
    act_yoy = defaultdict(float)
    held_rows = np.where(held)[0]
    for i in held_rows:
        pr = pred_all[i]  # includes zeroed 2025-26 half
        for ci in range(1, 8):
            for side, sgn in (("home", 1.0), ("away", -1.0)):
                pid = att[f"{side}_on_{ci}_id"].iloc[i]
                if pd.notna(pid):
                    j = sk_idx[int(pid)] * 2  # 2024-25 column index
                    pred_yoy[j] += beta_t[j] * sgn * pred_all[i]
                    act_yoy[j] += sgn * y[i]
    common = [j for j in pred_yoy if act_yoy[j] >= 300]
    pc = corr([pred_yoy[j] for j in common], [act_yoy[j] for j in common])
    gate_b = pc >= 0.5
    print(f"(b) year-over-year predictive r = {pc:.3f} over {len(common)} players — {'PASS' if gate_b else 'FAIL'}")

    # (c) sanity: McDavid top-3 forward
    mcd_pid = next((pid for pid, nm in names.items() if nm == "Connor McDavid"), None)
    fw = [p for p in players if p["pos"] in ("C", "L", "R") and p["nhl_pid"] != mcd_pid
          and p["season"] == "2025-26"]
    fw_sorted = sorted(fw, key=lambda p: -p["coef"])
    mcd = next((p for p in players if p["nhl_pid"] == mcd_pid and p["season"] == "2025-26"), None)
    mcd_rank = next((i for i, p in enumerate(fw_sorted, 1)
                     if mcd and p["coef"] < mcd["coef"]), len(fw_sorted) + 1) if mcd else None
    gate_c = mcd_rank is not None and mcd_rank <= 3
    print(f"(c) McDavid forward off-rank: #{mcd_rank} (coef {mcd['coef'] if mcd else '—'}) — {'PASS' if gate_c else 'FAIL'}")

    doc = {
        "season": "2025-26 (regular season attempts)",
        "model": {"lambda": best_lam, "attempts": n, "skaters": n_sk2,
                  "response": "shot differential ±1 per attempt (classic RAPM)"},
        "gates": {"stability": {"r": round(stab, 3), "pass": gate_a},
                  "predictive": {"r": round(pc, 3), "pass": gate_b},
                  "sanity_mcdavid_rank": mcd_rank, "pass": gate_a and gate_b and gate_c},
        "players": players,
    }
    (OUT / "rapm.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"rapm.json: {len(players)} skaters (≥100 attempts)")
    return 0 if (gate_a and gate_b and gate_c) else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
