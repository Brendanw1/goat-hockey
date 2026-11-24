"""§14 Component GAR — separate B2-pooled RAPMs per stat family, summed
into a goal-unit composite with weights MEASURED from our pbp (registered
§14). One pass, single-touch: components are descriptive attribution
surfaces; every stability stamp is reported, none edited after.

    python pipeline/build_component_gar.py
    -> hockey_mart/data/export/web/gar.json

Components (B2 pooled player design, λ=1000 — CV-chosen in every prior
fit; responses per the registered §14):
  EVO  xG-for (EV), offense design     goal units (v1-smooth response)
  EVD  xG-against (EV), defense design goal units
  PPO  PP attempts-for, incidence      goals × league PP-goals/PP-attempt
  SHD  SH attempts-against, incidence  goals × league SH-goals/SH-attempt
  FAC  faceoff differential, paired    goals × 0.006/win (declared)
  PEN  on-ice penalties drawn − taken, paired, goals × league-PP-xG-per-minor
Per-82 normalization: attributed pooled-era total × 82 / 2025-26 gp
(declared proxy: rate assumes the player's pooled-era on-ice share).
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_rapm_v7 import design, ridge_solve, corr  # noqa: E402
from build_rapm_diag import response_v1  # noqa: E402
from build_id_map import load_map  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
LAM = 1000.0
# §16 measured weights (calibrate_fac_pen.py) — replaces declared approximations
CAL = json.loads((ROOT / "hockey_mart" / "data" / "export" / "web" / "calibration.json").read_text()) \
    if (ROOT / "hockey_mart" / "data" / "export" / "web" / "calibration.json").exists() \
    else {"w_fac": 0.0076, "w_pen": 0.2794}
FLOOR = {"EVO": 300, "EVD": 300, "PPO": 300, "SHD": 100, "FAC": 500, "PEN": 200}


def split_stability(X, y, lam, n_fix, evn, floor):
    """Full fit + split-half coefficient stability + per-column counts."""
    yv = np.asarray(y, float)
    G = (X.T @ X).toarray()
    b = X.T @ yv
    beta = ridge_solve(G, b, lam, n_fix)
    G_e = (X[evn].T @ X[evn]).toarray(); b_e = X[evn].T @ yv[evn]
    be = ridge_solve(G_e, b_e, lam, n_fix); del G_e
    G_o = (X[~evn].T @ X[~evn]).toarray(); b_o = X[~evn].T @ yv[~evn]
    bo = ridge_solve(G_o, b_o, lam, n_fix); del G_o
    c_e = np.asarray((X[evn] != 0).sum(axis=0)).ravel()
    c_o = np.asarray((X[~evn] != 0).sum(axis=0)).ravel()
    tot = c_e + c_o
    both = [i for i in range(len(tot)) if tot[i] >= floor]
    stab = corr([be[i] for i in both], [bo[i] for i in both]) if len(both) > 10 else float("nan")
    return beta, tot, stab, both


def on_ice_entries(frame, season_col="season"):
    """Per-event [(pid, sign)] entries from the home/away on-ice slots,
    split by which TEAM the event belongs to (shooting side vs opponent
    side handled by the caller via event_team/home/away columns)."""
    hs = (frame["event_team_abbr"] == frame["home_abbr"]).to_numpy()
    entries, season_of, seasons_map = [], None, None
    s_arr = frame[season_col].astype(int).to_numpy()
    n = len(frame)
    arrs = {c: pd.to_numeric(frame[c], errors="coerce").to_numpy() for c in
            [f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]}
    home_is_team = hs
    out = []
    season_list = []
    for k in range(n):
        side = "home" if home_is_team[k] else "away"
        e = []
        for i in range(1, 8):
            pid = arrs[f"{side}_on_{i}_id"][k]
            if not np.isnan(pid):
                e.append((int(pid), 1.0))
        out.append(e)
        season_list.append(int(s_arr[k]))
    return out, season_list


def opponent_entries(frame, season_col="season"):
    """Same, but columns for the NON-event team (defense)."""
    hs = (frame["event_team_abbr"] == frame["home_abbr"]).to_numpy()
    s_arr = frame[season_col].astype(int).to_numpy()
    arrs = {c: pd.to_numeric(frame[c], errors="coerce").to_numpy() for c in
            [f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]}
    out, season_list = [], []
    for k in range(len(frame)):
        side = "away" if hs[k] else "home"
        e = []
        for i in range(1, 8):
            pid = arrs[f"{side}_on_{i}_id"][k]
            if not np.isnan(pid):
                e.append((int(pid), 1.0))
        out.append(e)
        season_list.append(int(s_arr[k]))
    return out, season_list


def signed_incidence2(entries, seasons, pids, signs=None):
    """entries per event; sign per entry defaults +1 (or taken from the
    tuple's second element when signs is None and tuples carry it).
    PRUNED (the §12 lesson): only (player, season) combos that occur get a
    column. FIXED-EFFECTS column appended (§14 dig-deeper fix): the first
    incidence designs had NO intercept, so the league base rate lived in
    the player coefficients — inflating their cross-half variance (PPO
    0.449, PEN 0.366). The intercept absorbs the mean; coefficients become
    rate DIFFERENCES vs average, the standard RAPM anchoring (v7's design()
    carries 8 fixed dims for exactly this reason)."""
    pairs = sorted({(pid, s) for e, s in zip(entries, seasons) for pid, _ in e})
    tidx = {t: i for i, t in enumerate(pairs)}
    n_ps = len(pairs)
    pair_to_pid = [t[0] for t in pairs]
    rows_i, cols_i, vals = [], [], []
    for k, (e, s) in enumerate(zip(entries, seasons)):
        for item in e:
            pid, sign = (item if isinstance(item, tuple) else (item, 1.0))
            if signs is not None:
                sign = signs[k]
            i = tidx.get((pid, s))
            if i is not None:
                rows_i.append(k); cols_i.append(i); vals.append(sign)
        rows_i.append(k); cols_i.append(n_ps); vals.append(1.0)  # intercept
    X = sparse.csr_matrix((vals, (rows_i, cols_i)), shape=(len(entries), n_ps + 1))
    return X, n_ps, pair_to_pid


def main() -> int:
    ev_all = pd.read_parquet(MART / "component_events.parquet")
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    ev = ev[ev["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    names = {}
    sub = ev[["event_player_1_id", "event_player_1_name"]].dropna()
    for pid, nm in zip(sub["event_player_1_id"].astype(int), sub["event_player_1_name"]):
        names[pid] = nm
    pos_by_pid = pd.read_parquet(MART / "shifts.parquet").groupby("pid")["pos"].first().to_dict()

    # measured weights from our pbp (registered: no invented constants)
    att = ev_all[ev_all["kind"] == "att"]
    pp_att = int((att["strength"] == "PP").sum())
    pp_goals = int(((att["strength"] == "PP") & (att["event"] == "Goal")).sum())
    sh_att = int((att["strength"] == "SH").sum())
    sh_goals = int(((att["strength"] == "SH") & (att["event"] == "Goal")).sum())
    W = {"pp": pp_goals / max(pp_att, 1), "sh": sh_goals / max(sh_att, 1),
         "fac": CAL["w_fac"], "pen": CAL["w_pen"]}
    print(f"weights: PP {W['pp']:.4f} (measured) | SH {W['sh']:.4f} (measured) | "
          f"FAC {W['fac']:.4f} (§16 measured) | PEN {W['pen']:.4f} (§16 measured)",
          flush=True)

    # career games (all seasons) — the pooled-era totals must be normalized
    # by the pooled workload, NOT 2025-26 gp (2-game call-ups exploded 41x)
    gpall = pd.read_parquet(MART / "shifts.parquet", columns=["game_id", "pid", "pos"])
    gpall = gpall[gpall["pid"].notna() & (gpall["pos"] != "G")]
    gp_career = gpall.groupby("pid")["game_id"].nunique().to_dict()
    gp25 = pd.read_parquet(MART / "shifts.parquet")
    gp25 = gp25[(gp25["game_id"] >= 2025020000) & (gp25["game_id"] <= 2025029999)
                & (gp25["pos"] != "G")].groupby("pid")["game_id"].nunique().to_dict()

    out = {}

    # ---- EVO / EVD: EV frame, B2 pooled design (v7's design()) ----
    y = response_v1(ev)
    even = (ev["game_id"] % 2 == 0).to_numpy()
    pids = None
    for kind, defend in (("EVO", False), ("EVD", True)):
        X, meta, n_terms, n_fix = design(ev, defend=defend, pooled=True)
        pids = list(meta["pids"])
        G = (X.T @ X).toarray(); b = X.T @ np.asarray(y, float)
        beta = ridge_solve(G, b, LAM, n_fix)
        c = np.asarray((X != 0).sum(axis=0)).ravel()[:n_terms]
        G_e = (X[even].T @ X[even]).toarray(); b_e = X[even].T @ np.asarray(y, float)[even]
        be = ridge_solve(G_e, b_e, LAM, n_fix); del G_e
        G_o = (X[~even].T @ X[~even]).toarray(); b_o = X[~even].T @ np.asarray(y, float)[~even]
        bo = ridge_solve(G_o, b_o, LAM, n_fix); del G_o
        c_e = np.asarray((X[even] != 0).sum(axis=0)).ravel()[:n_terms]
        c_o = np.asarray((X[~even] != 0).sum(axis=0)).ravel()[:n_terms]
        both_ev = [i for i in range(n_terms) if c_e[i] + c_o[i] >= FLOOR[kind]]
        stab = corr([be[i] for i in both_ev], [bo[i] for i in both_ev])
        vals = {int(p): {"total": float(beta[i]), "events": int(c_e[i] + c_o[i])}
                for i, p in enumerate(pids) if c_e[i] + c_o[i] >= FLOOR[kind]}
        out[kind] = {"stab": round(stab, 3), "n_terms": len(both_ev), "vals": vals}
        print(f"[{kind}] stab {stab:.3f} ({len(both_ev):,} terms ≥{FLOOR[kind]})", flush=True)

    seasons_all = sorted(ev_all["season"].unique().tolist())

    # ---- PPO / SHD: incidence on all-strength attempt rows ----
    for kind, want, use_opponents in (("PPO", "PP", False), ("SHD", "SH", True)):
        a = att[att["strength"] == want].reset_index(drop=True)
        if use_opponents:
            entries, seasons = opponent_entries(a)
        else:
            entries, seasons = on_ice_entries(a)
        X, n_ps, pair_to_pid = signed_incidence2(entries, seasons, pids)
        yv = np.ones(X.shape[0])
        evn = (a["game_id"].astype("int64").to_numpy() % 2 == 0)
        beta, tot, stab, both = split_stability(X, yv, LAM, 0, evn, FLOOR[kind])
        both = [i for i in both if i < n_ps]     # intercept col is not a player
        # NOTE: lam applies to ALL columns here (no fixed effects in this
        # minimal design) — declared: incidence components are unanchored
        # rate attributions, compared across players within component.
        vals = {int(pair_to_pid[i]): {"total": float(beta[i]), "events": int(tot[i])}
                for i in both}
        w = W["pp"] if kind == "PPO" else W["sh"]
        out[kind] = {"stab": round(stab, 3), "n_terms": len(both), "vals": vals,
                     "weight": round(w, 4)}
        print(f"[{kind}] stab {stab:.3f} ({len(both):,} terms ≥{FLOOR[kind]}) | w {w:.4f}",
              flush=True)

    # ---- FAC: paired winner(+1)/loser(-1) dot design ----
    fc = ev_all[ev_all["kind"] == "fc"].dropna(
        subset=["event_player_1_id", "event_player_2_id"])
    fac_pids = sorted(set(fc["event_player_1_id"].dropna().astype(int))
                      | set(fc["event_player_2_id"].dropna().astype(int)))
    entries_f, seasons_f = [], []
    for rec in fc.itertuples(index=False):
        entries_f.append([(int(rec.event_player_1_id), 1.0),
                          (int(rec.event_player_2_id), -1.0)])
        seasons_f.append(int(rec.season))
    Xf, n_f, fac_pair_pid = signed_incidence2(entries_f, seasons_f, fac_pids)
    evn_f = (fc["game_id"].astype("int64").to_numpy() % 2 == 0)
    # y=+1 with ±1 columns: minimize (β_w − β_l − 1)² + λ‖β‖² — the standard
    # differential formulation (y=0 was structurally null: b=0 → β→0, and
    # split-half corr of two near-zero vectors is sign-flip noise, −1.0)
    beta_f, tot_f, stab_f, both_f = split_stability(
        Xf, np.ones(Xf.shape[0]), LAM, 0, evn_f, FLOOR["FAC"])
    both_f = [i for i in both_f if i < n_f]      # intercept col is not a player
    vals = {int(fac_pair_pid[i]): {"total": float(beta_f[i]), "events": int(tot_f[i])}
            for i in both_f}
    out["FAC"] = {"stab": round(stab_f, 3), "n_terms": len(both_f), "vals": vals,
                  "weight": W["fac"]}
    print(f"[FAC] stab {stab_f:.3f} ({len(both_f):,} terms ≥{FLOOR['FAC']})", flush=True)

    # ---- PEN: paired drawn(+1 opponent on-ice)/taken(-1 committing on-ice) ----
    pen = ev_all[ev_all["kind"] == "pen"].dropna(subset=["event_player_1_id"]).reset_index(drop=True)
    hs_p = (pen["event_team_abbr"] == pen["home_abbr"]).to_numpy()
    s_p = pen["season"].astype(int).to_numpy()
    arrs_p = {c: pd.to_numeric(pen[c], errors="coerce").to_numpy() for c in
              [f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]}
    entries_p, seasons_p = [], []
    for k in range(len(pen)):
        committing = "home" if hs_p[k] else "away"
        drawn = "away" if committing == "home" else "home"
        e = []
        for i in range(1, 8):
            pid = arrs_p[f"{drawn}_on_{i}_id"][k]
            if not np.isnan(pid):
                e.append((int(pid), 1.0))          # drawn by the non-committing side
            pid2 = arrs_p[f"{committing}_on_{i}_id"][k]
            if not np.isnan(pid2):
                e.append((int(pid2), -1.0))        # taken by the committing side
        entries_p.append(e)
        seasons_p.append(int(s_p[k]))
    Xp, n_pp, pen_pair_pid = signed_incidence2(entries_p, seasons_p, pids)
    evn_p = (pen["game_id"].astype("int64").to_numpy() % 2 == 0)
    # same standard formulation as FAC (y=0 was structurally null)
    beta_p, tot_p, stab_p, both_p = split_stability(
        Xp, np.ones(Xp.shape[0]), LAM, 0, evn_p, FLOOR["PEN"])
    both_p = [i for i in both_p if i < n_pp]     # intercept col is not a player
    vals = {int(pen_pair_pid[i]): {"total": float(beta_p[i]), "events": int(tot_p[i])}
            for i in both_p}
    out["PEN"] = {"stab": round(stab_p, 3), "n_terms": len(both_p), "vals": vals,
                  "weight": round(W["pen"], 3)}
    print(f"[PEN] stab {stab_p:.3f} ({len(both_p):,} terms ≥{FLOOR['PEN']})", flush=True)

    # ---- composite GAR (goal units; per-82 via 2025-26 gp) ----
    # signs: EVO/PPO/FAC/PEN add; EVD/SHD SUBTRACT (their coefficients are
    # "against-added" — positive = worse). Totals = per-event coef × events.
    SIGN = {"EVO": 1.0, "EVD": -1.0, "PPO": 1.0, "SHD": -1.0, "FAC": 1.0, "PEN": 1.0}
    idmap = load_map()            # league id -> player-page id, for the links
    players = []
    for i, p in enumerate(pids):
        g = gp_career.get(int(p), 0)
        scale = 82.0 / g if g else 0.0
        row = {"nhl_pid": int(p), "pid": idmap.get(int(p)), "name": names.get(p, str(p)), "pos": pos_by_pid.get(p),
               "gp_2025": int(gp25.get(int(p), 0)), "gp_career": int(g)}
        s = 0.0
        # goal-unit components only: EVO/EVD (xG), PPO/SHD (count responses
        # × measured conversion rates). FAC/PEN betas are O(1) per event in
        # the y=+1 formulation — their goal-value conversion needs a
        # calibration pass (future); reported as RAW per-82 differentials.
        for comp, sign in (("EVO", 1.0), ("EVD", -1.0), ("PPO", 1.0), ("SHD", -1.0)):
            v = out[comp]["vals"].get(int(p))
            if v:
                goals = v["total"] * v["events"] * out[comp].get("weight", 1.0)
                row[comp.lower()] = round(sign * goals * scale, 2)
                s += sign * goals * scale
        for comp, sign in (("FAC", 1.0), ("PEN", 1.0)):
            v = out[comp]["vals"].get(int(p))
            if v:
                goals = v["total"] * out[comp]["weight"]  # per-event × weight
                row[comp.lower()] = round(sign * goals * scale, 2)
                s += sign * goals * scale
        row["gar82"] = round(s, 2)
        players.append(row)
    players.sort(key=lambda r: -r["gar82"])
    # display floor: >=100 career games — low-gp players carry noisy per-82
    # rates (Foote/Kiselevich/Mete floated to the top); kept in data, hidden
    # from the board. Model unchanged; this is a presentation rule.
    board = [p for p in players if p["gp_career"] >= 100]

    # hazard-13 guard: json.dumps writes literal NaN (invalid JSON) — walk
    # the doc and convert non-finite floats to None before the write
    def clean(o):
        if isinstance(o, float) and not math.isfinite(o):
            return None
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, list):
            return [clean(v) for v in o]
        return o

    doc = {"season": "2010-2026 pooled (components), per-82 = 82/career-gp",
           "display_floor_gp": 100,
           "composite": "gar82 = EVO + PPO*w_pp - EVD - SHD*w_sh + FAC*w_fac + "
                        "PEN*w_pen (all goal units, §16 measured weights)",
           "weights": {k: round(v, 4) for k, v in W.items()},
           "stability": {k: out[k]["stab"] for k in out},
           "floors": FLOOR,
           "players": board[:1000]}
    (WEB / "gar.json").write_text(json.dumps(clean(doc), separators=(",", ":")))
    print("top-10 GAR/82 (gp>=100):", [(p["name"], p["gar82"]) for p in board[:10]],
          flush=True)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
