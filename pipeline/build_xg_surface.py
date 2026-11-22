"""Surface the SHIPPED xG v1 model into the web docs — tooltips,
player impact, leaderboards. Deterministic bake (no model training):
re-fits the frozen §10 v1 spec inline (identical fallback path to
build_rapm_v6.score_response) and scores the existing feature mart.

    python pipeline/build_xg_surface.py
    -> shots/game_*.json  xg filled (EV attempts only — v1 trained EV;
       non-EV rows stay null, declared)
    -> players.json       impact.xg/.xg60/.gf_minus_xg/.ixg_attempts
    -> xg.json            leaderboards (xG, xG/60, finishing) + gates stamp
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import SplineTransformer

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
SEASON = 2025


def main() -> int:
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    onnet = ev["event"].isin(("Shot", "Goal")).to_numpy()
    # GOAT xG v2 — suite XG-G (§12 PASS: M2 LightGBM + isotonic, test AUC
    # 0.7493 / slope 0.955 / league −0.2%); supersedes v1 per ledger §12
    import joblib
    import lightgbm as lgb
    SUITE = ROOT / "hockey_mart" / "models" / "xg_suite" / "XG-G"
    art = joblib.load(SUITE / "model.joblib")
    feats = art["feats"]
    L = ev[[c for c in feats if c not in art["cat_dtypes"]]].copy()
    for c, cats in art["cat_dtypes"].items():
        L[c] = pd.Categorical(ev[c], categories=cats)
    rep = json.loads((SUITE / "report.json").read_text())
    val_auc = rep["test"]["auc"]
    ev["xg"] = art["iso"].predict(
        lgb.Booster(model_file=str(SUITE / "model.txt")).predict(L[feats]))
    # §10 amendment coverage: missed rows keep their scored xg at INFERENCE
    # (deserved xG — "if it flew true"); boards stay on-net, tooltips carry
    # both. Missed = frame-hits (posts/crossbar) + all wide misses.
    ev_miss = ev[~onnet].copy().reset_index(drop=True)
    ev = ev[onnet].copy().reset_index(drop=True)   # boards: on-net only
    print(f"[GOAT xG v2] suite test AUC {val_auc} (M2 + isotonic, §12 PASS) | "
          f"inference rows: {len(ev_miss):,} missed (deserved xG)", flush=True)

    # ---- 1. shot tooltips (EV match on game/period/name/clock) ----
    key = ["game_id", "period", "period_time"]
    lut = {}
    for src in (ev, ev_miss):
        for g, p, t, n, x in zip(src["game_id"], src["period"], src["period_time"],
                                 src["event_player_1_name"], src["xg"]):
            if pd.notna(n) and pd.notna(t) and pd.notna(x):
                lut.setdefault((int(g), int(p), str(t), str(n)), []).append(float(x))
    n_files = n_filled = 0
    for f in (WEB / "shots").glob("game_*.json"):
        doc = json.loads(f.read_text())
        ch = False
        for s in doc["shots"]:
            k = (int(s["g"]), int(s["p"]), str(s["tm"]), str(s["s"]))
            vals = lut.get(k)
            if vals:
                s["xg"] = round(sum(vals) / len(vals), 3)   # dup-clock avg (rare)
                n_filled += 1
                ch = True
        if ch:
            f.write_text(json.dumps(doc, separators=(",", ":")))
        n_files += 1
    print(f"[tooltips] {n_filled:,} shots xG-filled across {n_files} game docs")

    # ---- 2. player impact + leaderboards (current season) ----
    # id-space hazard #7: players.json pid = BDL id; mart = NHL id. Join by
    # normalized name (+ modal team to split same-name players).
    def norm(s):
        import unicodedata
        s = unicodedata.normalize("NFD", str(s or ""))
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
        return " ".join(s.lower().replace(".", "").replace("-", " ").split())

    s = ev[(ev["season"] == SEASON) & ev["event_player_1_id"].notna()].copy()
    s["pid"] = s["event_player_1_id"].astype(int)
    team_mod = s.groupby("pid")["event_team_abbr"].agg(
        lambda t: t.mode().iat[0] if len(t.mode()) else None)
    agg = s.groupby("pid").agg(xg=("xg", "sum"), goals=("target", "sum"),
                               attempts=("xg", "size"))

    players_doc = json.loads((WEB / "players.json").read_text())
    rows = players_doc["players"] if isinstance(players_doc["players"], list) \
        else list(players_doc["players"].values())
    by_key = {}
    for r in rows:
        by_key.setdefault((norm(r["name"]), r.get("team")), r)
        by_key.setdefault((norm(r["name"]), None), r)

    def lookup(pid):
        r = by_key.get((norm(names.get(pid, "")), team_mod.get(pid)))
        return r or by_key.get((norm(names.get(pid, "")), None))

    names = {}
    sub = s[["pid", "event_player_1_name"]].dropna()
    for pid, nm in zip(sub["pid"], sub["event_player_1_name"]):
        names[pid] = nm
    n_imp = 0
    board = []
    for pid, r in agg.iterrows():
        pr = lookup(int(pid))
        if pr is None:
            continue
        toi = (pr.get("usage") or {}).get("toi_min") or 0
        imp = pr.get("impact") or {}
        imp["ixg"] = round(float(r.xg), 1)
        imp["ixg60"] = round(float(r.xg) / toi * 60, 2) if toi else None
        imp["gf_minus_ixg"] = round(float(r.goals) - float(r.xg), 1)
        imp["ixg_attempts"] = int(r.attempts)
        pr["impact"] = imp
        n_imp += 1
        board.append({"pid": pr["pid"], "name": pr["name"], "team": pr.get("team"),
                      "pos": pr.get("pos"), "toi_min": toi,
                      "ixg": round(float(r.xg), 1),
                      "ixg60": round(float(r.xg) / toi * 60, 2) if toi else None,
                      "gf_minus_ixg": round(float(r.goals) - float(r.xg), 1),
                      "attempts": int(r.attempts)})
    (WEB / "players.json").write_text(json.dumps(players_doc, separators=(",", ":")))
    print(f"[players] impact xG fields written for {n_imp} players")

    # ---- full stat table (per-player, 2025-26) for the interactive boards:
    # rebound / rush / early-shift / shot-quality profile columns ----
    s["reb_att"] = s["rebound"]
    s["reb_goal"] = s["rebound"] * s["target"]
    s["reb_xg"] = s["xg"] * s["rebound"]
    s["rush_att"] = s["rush_v2"]
    s["rush_goal"] = s["rush_v2"] * s["target"]
    s["early_att"] = np.where(s["time_into_shift_s"] <= 20, 1.0, 0.0)
    s["early_goal"] = s["early_att"] * s["target"]
    s["early_xg"] = s["xg"] * s["early_att"]
    full = s.groupby("pid").agg(
        attempts=("xg", "size"), goals=("target", "sum"), ixg=("xg", "sum"),
        avg_dist=("dist", "mean"), reb_att=("reb_att", "sum"),
        reb_goal=("reb_goal", "sum"), reb_xg=("reb_xg", "sum"),
        rush_att=("rush_att", "sum"), rush_goal=("rush_goal", "sum"),
        early_att=("early_att", "sum"), early_goal=("early_goal", "sum"),
        early_xg=("early_xg", "sum"))
    stats = []
    for pid, r in full.iterrows():
        pr = lookup(int(pid))
        if pr is None:
            continue
        toi = (pr.get("usage") or {}).get("toi_min") or 0
        games = (pr.get("usage") or {}).get("games") or 0
        stats.append({
            "pid": pr["pid"], "name": pr["name"], "team": pr.get("team"),
            "pos": pr.get("pos"), "toi_min": toi, "games": games,
            "attempts": int(r.attempts), "goals": int(r.goals),
            "ixg": round(float(r.ixg), 1),
            "ixg60": round(float(r.ixg) / toi * 60, 2) if toi else None,
            "gf_minus_ixg": round(float(r.goals) - float(r.ixg), 1),
            "xg_per_att": round(float(r.ixg) / max(int(r.attempts), 1), 3),
            "avg_dist_ft": round(float(r.avg_dist), 1),
            "reb_share": round(float(r.reb_xg) / max(float(r.ixg), 1e-9) * 100, 1)
                         if r.ixg > 0 else None,
            "reb60": round(float(r.reb_att) / toi * 60, 2) if toi else None,
            "rush60": round(float(r.rush_att) / toi * 60, 2) if toi else None,
            "early_share": round(float(r.early_att) / max(int(r.attempts), 1) * 100, 1),
            "early60": round(float(r.early_att) / toi * 60, 2) if toi else None,
        })
    q = [b for b in board if b["toi_min"] and b["toi_min"] >= 300]
    doc = {"asof": players_doc.get("asof") or players_doc.get("meta", {}).get("asof"),
           "season": f"{SEASON}-{SEASON + 1}",
           "model": {"name": "GOAT xG v2", "val_auc": round(float(val_auc), 4),
                     "spec": "LightGBM on §12 features (dist/angle, sequence, flurry, "
                             "puck-travel, rush, time-into-shift) + isotonic; §12 PASS "
                             "(test AUC 0.7493, slope 0.955, league -0.2%)",
                     "coverage": "EV on-net attempts"},
           "by_ixg": sorted(board, key=lambda b: -b["ixg"])[:50],
           "by_ixg60": sorted(q, key=lambda b: -(b["ixg60"] or 0))[:50],
           "by_finishing": sorted(q, key=lambda b: -b["gf_minus_ixg"])[:50],
           "players": stats}
    (WEB / "xg.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"[xg.json] boards: ixg {len(doc['by_ixg'])} | ixg60 {len(doc['by_ixg60'])} "
          f"| finishing {len(doc['by_finishing'])}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
