"""§12-b RAPM bake — the wired surface. B2 pooled career terms, off+def
designs, v1-smooth response (baked mart column). Produces per-player
per-82 off/def values for /rapm + stability stamps.

    python pipeline/build_rapm_bake.py   # -> export/web/rapm.json (v5)
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_rapm_v7 import design, ridge_solve, corr  # noqa: E402
from build_id_map import load_map  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
LAM = 1000.0


def main() -> int:
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    ev = ev[ev["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    y = ev["xg_v1"].to_numpy()
    names = {}
    sub = ev[["event_player_1_id", "event_player_1_name"]].dropna()
    for pid, nm in zip(sub["event_player_1_id"].astype(int), sub["event_player_1_name"]):
        names[pid] = nm
    pos_by_pid = pd.read_parquet(MART / "shifts.parquet").groupby("pid")["pos"].first().to_dict()
    gp = pd.read_parquet(MART / "shifts.parquet", columns=["game_id", "pid", "pos"])
    gp = gp[gp["pid"].notna() & (gp["pos"] != "G")].groupby("pid")["game_id"].nunique().to_dict()
    even = (ev["game_id"] % 2 == 0).to_numpy()

    out = {}
    for kind, defend in (("off", False), ("def", True)):
        X, meta, n_terms, n_fix = design(ev, defend=defend, pooled=True)
        G = (X.T @ X).toarray(); b = X.T @ y
        beta = ridge_solve(G, b, LAM, n_fix)
        c = np.asarray((X != 0).sum(axis=0)).ravel()[:n_terms]
        G_e = (X[even].T @ X[even]).toarray(); b_e = X[even].T @ y[even]
        be = ridge_solve(G_e, b_e, LAM, n_fix); del G_e
        G_o = (X[~even].T @ X[~even]).toarray(); b_o = X[~even].T @ y[~even]
        bo = ridge_solve(G_o, b_o, LAM, n_fix); del G_o
        c_e = np.asarray((X[even] != 0).sum(axis=0)).ravel()[:n_terms]
        c_o = np.asarray((X[~even] != 0).sum(axis=0)).ravel()[:n_terms]
        both = [i for i in range(n_terms) if c_e[i] + c_o[i] >= 300]
        stab = corr([be[i] for i in both], [bo[i] for i in both])
        vals = {int(p): {"beta": float(beta[i]), "events": int(c_e[i] + c_o[i])}
                for i, p in enumerate(meta["pids"]) if c_e[i] + c_o[i] >= 100}
        out[kind] = {"stab": round(stab, 3), "vals": vals}
        print(f"[{kind}] stab {stab:.3f} ({len(both):,} terms)", flush=True)

    idmap = load_map()            # league id -> player-page id, for the links
    players = []
    for p, off in out["off"]["vals"].items():
        d = out["def"]["vals"].get(p)
        g = gp.get(int(p), 0)
        scale = 82.0 / g if g else 0.0
        ppos = pos_by_pid.get(int(p))
        ppos = None if ppos is None or (isinstance(ppos, float) and np.isnan(ppos)) else ppos
        players.append({"nhl_pid": int(p), "pid": idmap.get(int(p)), "name": names.get(p, str(p)),
                        "pos": ppos, "gp_career": int(g),
                        "off82": round(off["beta"] * off["events"] * scale, 2),
                        "def82": round(d["beta"] * d["events"] * scale, 2) if d else None,
                        "events": off["events"]})
    players.sort(key=lambda r: -r["off82"])
    # display floor (same presentation rule as component GAR): low-gp
    # players carry noisy per-82 rates; kept in data, hidden from board
    players = [p for p in players if p["gp_career"] >= 100]

    doc = {"season": "2010-2026 pooled (EV on-net)",
           "design": "B2 pooled career terms (2,751) + v1-smooth response",
           "label": "descriptive attribution — §12-b cell (owner-confirmed)",
           "stability": {"off_coef": out["off"]["stab"], "def_coef": out["def"]["stab"],
                         "note": "coefficient-level; prediction-level 0.99 (diag §12-b)"},
           "gates": {"stability_off": 0.574, "yoy": 0.512, "mcdavid_rank": 1,
                     "elite": "3/8"},
           "players": players[:1000]}
    (WEB / "rapm.json").write_text(json.dumps(doc, separators=(",", ":")))
    print("rapm.json v5:", len(players), "players | top-5:",
          [(p["name"], p["off82"]) for p in players[:5]], flush=True)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
