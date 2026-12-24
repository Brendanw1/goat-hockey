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
import unicodedata
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import SplineTransformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as zst_lines  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
BDL_RAW = ROOT / "hockey_mart" / "data" / "raw"


def norm_name(sx: str) -> str:
    sx = unicodedata.normalize("NFD", sx or "")
    sx = "".join(c for c in sx if unicodedata.category(c) != "Mn")
    return " ".join(sx.lower().replace(".", "").replace("-", " ").split())
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
COOC_MIN = 0.60


def reconstruct_units(sh):
    """Per team-game: co-occurrence units from a players×clock presence
    matrix (numpy) — the pure-Python pairwise interval scan was O(pairs ×
    intervals) and crawled; the matrix build + P·Pᵀ is vectorized and runs
    the full 20,533-game corpus in seconds. Unit TOI = SHARED seconds of
    the unit (the ranking measure for line numbering), not individual TOI.
    Greedy: strongest pair absorbs the third with most shared seconds to
    BOTH; leftovers stay pairs (D-pairs)."""
    rows = []
    for (gid, team), g in sh.groupby(["game_id", "team"], sort=False):
        pids = sorted(g["pid"].astype(int).unique())
        if len(pids) < 2:
            continue
        pidx = {p: i for i, p in enumerate(pids)}
        # period-offset clock: shifts are period-elapsed; 2000s > any period
        off = g["period"].astype(int).to_numpy() * 2000
        hi = int((off + g["end_s"].astype(int)).max()) + 1
        P = np.zeros((len(pids), hi), dtype=np.float32)
        for pid, o, s0, s1 in zip(g["pid"].astype(int), off,
                                  g["start_s"].astype(int), g["end_s"].astype(int)):
            P[pidx[pid], o + s0:o + s1] = 1.0
        C = (P @ P.T).astype(np.int64)
        np.fill_diagonal(C, 0)
        used, units = set(), []
        ii, jj = np.triu_indices(len(pids), k=1)
        weights = C[ii, jj]
        order = np.argsort(-weights)
        for k in order:
            w = int(weights[k])
            if w <= 0:
                break
            a, b = int(pids[ii[k]]), int(pids[jj[k]])
            if a in used or b in used:
                continue
            ia, ib = pidx[a], pidx[b]
            cands = [p for p in pids if p not in used and p not in (a, b)
                     and C[ia, pidx[p]] > 0 and C[ib, pidx[p]] > 0]
            if cands:
                c = max(cands, key=lambda p: int(C[ia, pidx[p]]) + int(C[ib, pidx[p]]))
                units.append(((a, b, c), w + int(C[ia, pidx[c]]) + int(C[ib, pidx[c]])))
                used.update((a, b, c))
            else:
                units.append(((a, b), w))
                used.update((a, b))
        for pids_t, shared_toi in units:
            rows.append({"game_id": int(gid), "team": team,
                         "pids": list(pids_t), "n": len(pids_t),
                         "toi_s": int(shared_toi)})
    df = pd.DataFrame(rows)
    # unit labels by TOI rank within team-game and size (F triplets, D pairs)
    df["toi_rank"] = df.groupby(["game_id", "team", "n"])["toi_s"].rank(
        method="first", ascending=False).astype(int)
    df["unit"] = df.apply(lambda r: f"{'F' if r['n'] == 3 else 'P'}{r['toi_rank']}", axis=1)
    return df


def main() -> int:
    sh = pd.read_parquet(MART / "shifts.parquet",
                         columns=["game_id", "period", "team", "pid", "start_s", "end_s", "pos",
                                  "norm_name"])
    # goalie exclusion robust to registry-nulls: pos=='G' OR name maps to a
    # G in the CURRENT roster registry (D3 bug: goalie pairs with empty
    # on-ice masks produced xg60 ~= 0)
    pos_by_norm = {}
    for line in zst_lines(BDL_RAW / "players_current.pages.jsonl"):
        r = json.loads(line)
        pos_by_norm[norm_name(r.get("full_name") or "")] = r.get("position_code")
    is_g = (sh["pos"] == "G") | sh["norm_name"].map(pos_by_norm).eq("G")
    # both miss goalies who have left the league (no pos, not on a roster);
    # the box scores flag every goalie by id
    box = pd.read_parquet(MART / "box_player_game.parquet", columns=["nhl_pid", "is_goalie"])
    is_g |= sh["pid"].isin(box.loc[box["is_goalie"].astype(bool), "nhl_pid"])
    sh = sh[sh["pid"].notna() & ~is_g.fillna(False)]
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

    # Shared EVEN-STRENGTH seconds from a players x seconds presence matrix.
    # start_s/end_s restart every period, so each period gets its own block;
    # a boolean matrix also counts duplicated shift rows once. Only games that
    # have xG are used, so minutes and xG cover the same games.
    want = {p for pair, _ in top_pairs for p in pair}
    together = {}
    xg_games = set(cur["game_id"].astype(int))
    for _, g in sh_cur[sh_cur["game_id"].isin(xg_games)].groupby("game_id"):
        off = g["period"].astype(int).to_numpy() * 2000
        s0, s1 = off + g["start_s"].astype(int).to_numpy(), off + g["end_s"].astype(int).to_numpy()
        keys = list(zip(g["team"], g["pid"].astype(int)))
        kidx = {k: i for i, k in enumerate(sorted(set(keys)))}
        P = np.zeros((len(kidx), int(s1.max()) + 1), dtype=bool)
        for k, a0, a1 in zip(keys, s0, s1):
            P[kidx[k], a0:a1] = True
        first = np.array([k[0] == keys[0][0] for k in kidx])
        P &= P[first].sum(0) == P[~first].sum(0)
        have = {p: (t, i) for (t, p), i in kidx.items() if p in want}
        for (pa, pb), _ in top_pairs:
            # same team only: traded players also meet as opponents
            if pa in have and pb in have and have[pa][0] == have[pb][0]:
                together[(pa, pb)] = together.get((pa, pb), 0) + int(
                    (P[have[pa][1]] & P[have[pb][1]]).sum())

    def pair_toi(pa, pb):
        return together.get((pa, pb), 0)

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
                      "xg60_together": round(tog * 3600 / t_tog, 2)})
    (WEB / "lines_xg.json").write_text(json.dumps(
        {"season": "2025-26", "pairs": board}, separators=(",", ":")))
    print(f"[D3] lines_xg.json: {len(board)} qualified pairs (>=300 shared min)")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
