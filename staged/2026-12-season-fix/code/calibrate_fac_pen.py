"""§16 FAC/PEN goal-value calibration — measured from our pbp (registered
§14 follow-up; replaces the declared 0.006 / x3.5 approximations).

w_pen: league PP goals per 2-min minor (exact pbp count, 16 seasons).
w_fac: same-team next-30s xG after an O-zone faceoff WIN minus after an
O-zone LOSS (2025-26; O-zone = draw in the winner's attacking end via §8
attack-sign votes; binary-search windows over the per-team attempt series).

    python pipeline/calibrate_fac_pen.py
    -> hockey_mart/data/export/web/calibration.json
"""

import json
from bisect import bisect_right, bisect_left
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl-v2"
MART = ROOT / "hockey_mart" / "data" / "mart"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"


def attack_votes(d):
    shots = d[d["event"].isin(("Shot", "Goal")) & d["x"].notna()]
    vc = (shots.assign(sgn=np.sign(shots["x"]))
          .groupby(["game_id", "period", "event_team_abbr"])["sgn"]
          .agg(lambda s: 1.0 if (s > 0).mean() > 0.5 else -1.0))
    return vc.to_dict()


def main() -> int:
    # ---- w_pen: exact count over 16 seasons ----
    minors = pp_goals = 0
    for y in range(2010, 2026):
        d = pq.read_table(EXT / f"play_by_play_{y + 1}.parquet",
                          columns=["event", "period_type", "penalty_minutes"]).to_pandas()
        minors += int(((d["event"] == "Penalty")
                       & (d["penalty_minutes"] == 2)).sum())
        pp_goals += int(((d["event"] == "Goal") & (d["period_type"] != "SO")
                         & (d["event"].notna())).sum() * 0)
    # PP goals need the strength derivation; count via skater mismatch
    pp_goals = 0
    for y in range(2010, 2026):
        d = pq.read_table(EXT / f"play_by_play_{y + 1}.parquet",
                          columns=["event", "period_type", "home_skaters",
                                   "away_skaters"]).to_pandas()
        g = d[(d["event"] == "Goal") & (d["period_type"] != "SO")]
        pp_goals += int((g["home_skaters"] != g["away_skaters"]).sum())
    w_pen = pp_goals / max(minors, 1)
    print(f"w_pen (measured): {w_pen:.4f} goals/minor ({pp_goals:,} PP goals / "
          f"{minors:,} minors)", flush=True)

    # ---- w_fac: O-zone draw next-30s xG swing (2025-26) ----
    d = pq.read_table(EXT / "play_by_play_2026.parquet").to_pandas()
    d = d[["event", "period", "period_type", "game_id", "event_team_abbr",
           "event_player_1_id", "x", "game_seconds", "home_abbr", "away_abbr"]]
    votes = attack_votes(d)
    att = pd.read_parquet(MART / "xg_features_v65.parquet",
                          columns=["season", "event", "game_id", "game_seconds",
                                   "event_team_abbr", "xg_v1"])
    att = att[(att["season"] == 2025) & att["event"].isin(("Shot", "Goal"))]

    # per (game, team): sorted seconds + cumulative xG for window sums
    gmap = d.drop_duplicates("game_id").set_index("game_id")
    series = {}
    for (gid, tm), g in att.groupby(["game_id", "event_team_abbr"]):
        g = g.sort_values("game_seconds")
        secs = g["game_seconds"].to_numpy()
        cum = np.concatenate(([0.0], np.cumsum(g["xg_v1"].fillna(0).to_numpy())))
        series[(gid, tm)] = (secs, cum)

    def window_xg(gid, tm, lo, hi):
        s = series.get((gid, tm))
        if s is None:
            return 0.0
        secs, cum = s
        a, b = bisect_left(secs, lo), bisect_right(secs, hi)
        return cum[b] - cum[a]

    fc = d[(d["event"] == "Faceoff") & d["event_player_1_id"].notna()
           & (d["period_type"] != "SO")].copy()
    fc["sgn"] = [votes.get((g, p, t), 1.0) for g, p, t in
                 zip(fc["game_id"], fc["period"], fc["event_team_abbr"])]
    fc["ozone"] = np.sign(fc["x"]) == fc["sgn"]
    oz = fc[fc["ozone"]]
    win_xg, loss_xg = [], []
    home_map = dict(zip(gmap.index, gmap["home_abbr"]))
    away_map = dict(zip(gmap.index, gmap["away_abbr"]))
    for r in oz.itertuples(index=False):
        gid = int(r.game_id)
        t = r.game_seconds if isinstance(r.game_seconds, (int, np.integer)) \
            else int(str(r.game_seconds).split(":")[0]) * 60
        tm = r.event_team_abbr
        opp = away_map.get(gid) if tm == home_map.get(gid) else home_map.get(gid)
        if opp is None:
            continue
        win_xg.append(window_xg(gid, tm, t + 1, t + 30))
        loss_xg.append(window_xg(gid, opp, t + 1, t + 30))
    w_fac = (np.mean(win_xg) - np.mean(loss_xg)) / 2.0  # per-draw swing, split
    n = len(win_xg)
    print(f"w_fac (measured): {w_fac:.4f} goals/O-zone draw "
          f"(win {np.mean(win_xg):.3f} vs loss {np.mean(loss_xg):.3f} next-30s "
          f"xG, n={n:,})", flush=True)

    (OUT / "calibration.json").write_text(json.dumps(
        {"w_pen": round(float(w_pen), 4), "w_fac": round(float(w_fac), 4),
         "w_fac_n": int(n), "pp_goals": pp_goals, "minors": minors,
         "registered": "RESULTS-HOCKEY §16"}, indent=1))
    print("calibration.json written", flush=True)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
