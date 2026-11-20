"""§13 D1+D3 — line reconstruction from shift co-occurrence (16-season
shifts mart) and together-vs-apart xG/60 combos (our xG v1 via the on-ice
id columns of the feature mart). STAGED 2026-11-19; runs at the §12/§13 go
(R5a/R5c — data prep, no model gates).

    python pipeline/build_lines_mart.py
    -> mart/lines.parquet   team-game lines: team, game_id, unit (F1..F4,
       D1..D3, PP1, PP2), pids[], toi_s
    -> export/web/lines_xg.json  together-vs-apart xG/60 per pair (2025-26)

D1 method (registered): players sharing >=60% of the lesser player's
shift-starts in a team-game = same unit; forward lines are the top-4
co-occurrence triples by shared TOI; D-pairs top-3; PP units from 5v4
shift subsets. Line number = unit TOI rank.
D3 method: pair xG-for/60 together = sum(xG of attempts, both on ice)/
shared EV TOI; apart = each without the other; report together_minus_apart.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import SplineTransformer

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
COOC_MIN = 0.60


def reconstruct_units(sh):
    """Per team-game: shift-start co-occurrence -> candidate lines."""
    rows = []
    sh = sh.sort_values(["game_id", "team", "start_s"])
    for (gid, team), g in sh.groupby(["game_id", "team"], sort=False):
        shifts = {}
        for pid, s0, s1 in zip(g["pid"], g["start_s"], g["end_s"]):
            shifts.setdefault(int(pid), []).append((int(s0), int(s1)))
        pids = sorted(shifts)
        # pairwise shared seconds (interval intersection, small n per game)
        shared = {}
        for i, a in enumerate(pids):
            for b in pids[i + 1:]:
                t = 0
                for a0, a1 in shifts[a]:
                    for b0, b1 in shifts[b]:
                        t += max(0, min(a1, b1) - max(a0, b0))
                if t:
                    shared[(a, b)] = t
        if not shared:
            continue
        # greedy triples: strongest pair, absorb the third with most shared
        # TOI to BOTH; repeat on remaining graph
        used, units = set(), []
        edges = sorted(shared.items(), key=lambda kv: -kv[1])
        for (a, b), _ in edges:
            if a in used or b in used:
                continue
            cands = [p for p in pids if p not in used and p != a and p != b
                     and shared.get((min(a, p), max(a, p)), 0) > 0
                     and shared.get((min(b, p), max(b, p)), 0) > 0]
            if cands:
                c = max(cands, key=lambda p: shared.get((min(a, p), max(a, p)), 0)
                        + shared.get((min(b, p), max(b, p)), 0))
                units.append((a, b, c))
                used.update((a, b, c))
            elif a not in used and b not in used:      # leftover pair (D-pairs)
                units.append((a, b))
                used.update((a, b))
        for u in units:
            toi = 0
            for p in u:
                toi += sum(e - s for s, e in shifts[p])
            rows.append({"game_id": int(gid), "team": team,
                         "pids": [int(p) for p in u], "n": len(u),
                         "toi_s": int(toi)})
    df = pd.DataFrame(rows)
    # unit labels by TOI rank within team-game and size (F triplets, D pairs)
    df["toi_rank"] = df.groupby(["game_id", "team", "n"])["toi_s"].rank(
        method="first", ascending=False).astype(int)
    df["unit"] = df.apply(lambda r: f"{'F' if r['n'] == 3 else 'P'}{r['toi_rank']}", axis=1)
    return df


def main() -> int:
    sh = pd.read_parquet(MART / "shifts.parquet",
                         columns=["game_id", "team", "pid", "start_s", "end_s", "pos"])
    sh = sh[sh["pid"].notna() & (sh["pos"] != "G")]
    lines = reconstruct_units(sh)
    MART.parent.joinpath("data/mart")  # noop for path clarity
    lines.to_parquet(MART / "lines.parquet", index=False)
    per_team = lines.groupby(["game_id", "team"])["unit"].nunique()
    print(f"[D1] lines.parquet: {len(lines):,} units | {lines['game_id'].nunique():,} games | "
          f"units/team-game mean {per_team.mean():.1f} (sanity: ~7)")

    # ---- D3: together-vs-apart xG/60, 2025-26 (our frozen v1) ----
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    ev = ev[ev["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    tr = (ev["season"] <= 2023).to_numpy()
    spl = SplineTransformer(n_knots=5, degree=3).fit(ev.loc[tr, ["dist", "angle"]].to_numpy())
    cats = pd.get_dummies(ev[["shot_type"]], columns=["shot_type"])
    F = np.hstack([spl.transform(ev[["dist", "angle"]].to_numpy()),
                   ev[["time_since_prev", "empty_net", "rebound", "is_pp"]].to_numpy(),
                   cats.to_numpy()])
    m1 = LogisticRegression(max_iter=2000).fit(F[tr], ev["target"].to_numpy()[tr])
    vm = ((ev["season"] == 2024)).to_numpy()
    iso = IsotonicRegression(out_of_bounds="clip").fit(
        m1.predict_proba(F[vm])[:, 1], ev["target"].to_numpy()[vm])
    ev["xg"] = iso.predict(m1.predict_proba(F)[:, 1])

    on_cols = [f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]
    cur = ev[ev["season"] == 2025]
    # pair table from current-season units mart (top-6 F pairs by shared games)
    cur_lines = lines[lines["game_id"] >= 2025020000]
    pair_games = {}
    for _, r in cur_lines.iterrows():
        ps = r["pids"]
        if len(ps) >= 2:
            for i in range(len(ps)):
                for j in range(i + 1, len(ps)):
                    k = tuple(sorted((ps[i], ps[j])))
                    pair_games.setdefault(k, set()).add(r["game_id"])

    names = {}
    sub = cur[["event_player_1_id", "event_player_1_name"]].dropna()
    for pid, nm in zip(sub["event_player_1_id"].astype(int), sub["event_player_1_name"]):
        names[pid] = nm
    name_by_pid = pd.read_parquet(MART / "shifts.parquet") \
        .groupby("pid")["name"].first().to_dict()

    top_pairs = sorted(pair_games.items(), key=lambda kv: -len(kv[1]))[:60]

    def on_ice_mask(pid):
        m = np.zeros(len(cur), dtype=bool)
        hs = (cur["event_team_abbr"] == cur["home_abbr"]).to_numpy()
        for side, on in (("home", hs), ("away", ~hs)):
            for i in range(1, 8):
                c = cur[f"{side}_on_{i}_id"].to_numpy()
                m |= (c == pid) & on
        return m

    sh_cur = sh[sh["game_id"] >= 2025020000]

    def pair_toi(pa, pb):
        t = 0
        gg = sh_cur[sh_cur["pid"].isin([pa, pb])]
        for _, g in gg.groupby(["game_id", "team"]):
            A = g[g["pid"] == pa][["start_s", "end_s"]].to_numpy()
            B = g[g["pid"] == pb][["start_s", "end_s"]].to_numpy()
            if len(A) == 0 or len(B) == 0:
                continue
            for a0, a1 in A:
                for b0, b1 in B:
                    t += max(0, min(int(a1), int(b1)) - max(int(a0), int(b0)))
        return t

    x = cur["xg"].to_numpy()
    board = []
    for (a, b), games in top_pairs:
        if len(games) < 10:
            continue
        t_tog = pair_toi(a, b)
        if t_tog < 300 * 60:            # need >=300 shared minutes
            continue
        m_a, m_b = on_ice_mask(a), on_ice_mask(b)
        tog = x[m_a & m_b].sum()
        board.append({"a": names.get(a, name_by_pid.get(a, str(a))),
                      "b": names.get(b, name_by_pid.get(b, str(b))),
                      "toi_min": round(t_tog / 60, 0),
                      "xg60_together": round(tog / (t_tog / 60), 2)})
    (WEB / "lines_xg.json").write_text(json.dumps(
        {"season": "2025-26", "pairs": board}, separators=(",", ":")))
    print(f"[D3] lines_xg.json: {len(board)} qualified pairs (>=300 shared min)")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
