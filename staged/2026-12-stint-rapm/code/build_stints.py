"""Part A/B data: one row per 5v5 stint, both teams and both goalies.

    python build_stints.py 2010 2011 ...   -> ../data/stints_<season>.parquet

Clock: every game is laid out on 3 x 1200 seconds, so nothing can overlap
across periods. Second t covers (t, t+1]. An event logged at period second s
belongs to second s-1: the skaters who were on the ice when it happened, not
the ones who jumped on after the whistle.
Frame: z = +1 is the HOME team's offensive zone, -1 its defensive zone.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/brendanwaterval/Projects/goat-hockey/hockey_mart/data")
OUT = Path(__file__).resolve().parent.parent / "data"
T = 3600
FO_WINDOW = 15
UNBLOCKED = ("GOAL", "SHOT", "MISSED_SHOT")
LOCATED = UNBLOCKED + ("BLOCKED_SHOT", "HIT", "GIVEAWAY", "TAKEAWAY", "PENALTY", "FACEOFF")


def zone_track(sec, z, is_fo, period):
    """Per-second puck zone and crossings from located events in time order.
    Returns zone[T] and a list of (second, from_zone, to_zone)."""
    zone = np.full(T, 9, np.int8)
    cross = []
    for i in range(len(sec)):
        s1, z1, p1 = sec[i], z[i], period[i]
        last = i + 1 == len(sec) or period[i + 1] != p1
        s2 = p1 * 1200 if last else sec[i + 1]
        if s2 <= s1 and not (not last and z[i + 1] != z1 and not is_fo[i + 1]):
            continue
        if last or is_fo[i + 1] or z[i + 1] == z1:
            zone[s1:s2] = z1
            continue
        z2 = z[i + 1]
        step = 1 if z2 > z1 else -1
        n = abs(z2 - z1)
        cuts = [s1 + (s2 - s1) * (k + 1) // (n + 1) for k in range(n)]
        a, cur = s1, z1
        for c in cuts:
            zone[a:c] = cur
            cross.append((min(max(c - 1, a), p1 * 1200 - 1), cur, cur + step))   # last second in the old zone
            a, cur = c, cur + step
        zone[a:s2] = cur
    return zone, cross


def pbp_file(season):
    """Files are named by end year, but 2014-2018 hold the season after.
    Trust the game ids inside, newest name first (2018-19 is there twice)."""
    for y in (season + 1, season, season - 1):
        f = ROOT / f"external/fastRhockey-nhl/play_by_play_{y}.parquet"
        g = pd.read_parquet(f, columns=["game_id"]).game_id.dropna()
        if int(g.iloc[0]) // 1_000_000 == season:
            return f
    raise FileNotFoundError(f"no play-by-play on disk for {season}-{season + 1}")


def build(season):
    lo, hi = season * 1_000_000 + 20_001, season * 1_000_000 + 30_000
    box = pd.read_parquet(ROOT / "mart/box_player_game.parquet",
                          columns=["season", "nhl_pid", "is_goalie"], filters=[("season", "==", season)])
    goalies = set(box.loc[box.is_goalie.astype(bool), "nhl_pid"].astype(int))
    sh = pd.read_parquet(ROOT / "mart/shifts.parquet",
                         columns=["game_id", "period", "team", "pid", "start_s", "end_s"],
                         filters=[("game_id", ">=", lo), ("game_id", "<", hi), ("period", "<=", 3)])
    sh = sh.dropna().astype({"pid": int, "period": int, "start_s": int, "end_s": int})
    pb = pd.read_parquet(pbp_file(season),
                         columns=["game_id", "event_type", "event_idx", "period", "period_seconds",
                                  "event_team_abbr", "home_abbr", "x", "xg"])
    pb = pb[pb.game_id.notna() & pb.period_seconds.notna() & pb.period.le(3)]
    pb = pb.astype({"game_id": int, "period": int, "period_seconds": int})
    pb = pb[(pb.game_id >= lo) & (pb.game_id < hi)].drop_duplicates(["game_id", "event_idx"])
    homes = pb.groupby("game_id").home_abbr.first()
    pb = pb[pb.event_type.isin(LOCATED)].sort_values(["game_id", "period", "period_seconds", "event_idx"])
    by_game = {g: d for g, d in pb.groupby("game_id")}
    qa = {"season": season, "games_shifts": int(sh.game_id.nunique()), "games_pbp": len(by_game),
          "no_pbp": 0, "bad_team": 0, "dir_votes": [0, 0], "bad_goalie_s": 0, "s_5v5": 0,
          "xg_missing_5v5": 0, "shots_5v5": 0, "cross_gap_s": []}
    parts, shots = [], []
    for g, d in sh.groupby("game_id"):
        e = by_game.get(g)
        if e is None:
            qa["no_pbp"] += 1
            continue
        h, tm = homes[g], d.team.unique()
        if len(tm) != 2 or h not in tm:
            qa["bad_team"] += 1
            continue
        away = [t for t in tm if t != h][0]
        # ---- presence matrix, players x seconds
        pids = np.sort(d.pid.unique())
        ix = {p: i for i, p in enumerate(pids)}
        side = d.groupby("pid").team.first().reindex(pids).to_numpy() == h
        G = np.array([p in goalies for p in pids])
        M = np.zeros((len(pids), T), bool)
        off = (d.period.to_numpy() - 1) * 1200
        for p, o, a, b in zip(d.pid, off, d.start_s, d.end_s):
            M[ix[p], o + a:o + min(b, 1200)] = True
        hs, as_, hg, ag = (M[side & ~G], M[~side & ~G], M[side & G], M[~side & G])
        ten = (hs.sum(0) == 5) & (as_.sum(0) == 5)
        ok = ten & (hg.sum(0) == 1) & (ag.sum(0) == 1)
        qa["bad_goalie_s"] += int((ten & ~ok).sum())
        qa["s_5v5"] += int(ok.sum())
        # ---- events
        per, s = e.period.to_numpy(), e.period_seconds.clip(0, 1200).to_numpy()
        sec = (per - 1) * 1200 + s
        typ, home_ev = e.event_type.to_numpy(), (e.event_team_abbr == h).to_numpy()
        ub = np.isin(typ, UNBLOCKED)
        cell = np.maximum(sec - 1, (per - 1) * 1200).clip(0, T - 1)
        lead = np.zeros(T, int)
        for t, hm in zip(sec[typ == "GOAL"], home_ev[typ == "GOAL"]):
            lead[min(t, T):] += 1 if hm else -1
        # ---- attack direction: one vote per unblocked shot, pooled over the game
        x, flip = e.x.to_numpy(float), np.where(per % 2 == 1, 1, -1)
        v = np.sign(x) * np.where(home_ev, 1, -1) * flip
        v = v[ub & np.isfinite(x) & (np.abs(x) > 25)]
        d0 = 1 if v.sum() >= 0 else -1
        qa["dir_votes"][0] += int((v == d0).sum())
        qa["dir_votes"][1] += len(v)
        loc = np.isfinite(x)
        z = np.where(np.abs(x) <= 25, 0, np.sign(x) * flip * d0)
        z = np.where(loc, z, 0).astype(int)
        zone, cross = zone_track(sec[loc], z[loc], (typ == "FACEOFF")[loc], per[loc])
        fo = np.full(T, 9, np.int8)
        for t, zz in zip(sec[loc & (typ == "FACEOFF")], z[loc & (typ == "FACEOFF")]):
            fo[t:min(t + FO_WINDOW, (t // 1200 + 1) * 1200)] = zz
        # ---- stints
        ch = np.ones(T, bool)
        ch[1:] = (M[:, 1:] != M[:, :-1]).any(0) | (lead[1:] != lead[:-1])
        ch[[0, 1200, 2400]] = True
        sid = np.cumsum(ch) - 1
        st = np.where(ch)[0]
        n = len(st)
        keep = np.where(ok[st])[0]
        if not len(keep):
            continue
        bc = lambda idx, w=None: np.bincount(sid[idx], w, n)
        arr = {"season": np.full(n, season), "game": np.full(n, g), "start": st,
               "dur": np.diff(np.r_[st, T]), "lead": lead[st]}
        xg = e.xg.to_numpy(float)
        qa["shots_5v5"] += int((ub & ok[cell]).sum())
        qa["xg_missing_5v5"] += int((ub & ok[cell] & ~np.isfinite(xg)).sum())
        for hm, c in ((True, "h"), (False, "a")):
            m = ub & (home_ev == hm)
            arr[f"xg_{c}"] = bc(cell[m & np.isfinite(xg)], xg[m & np.isfinite(xg)])
            arr[f"nox_{c}"] = bc(cell[m & ~np.isfinite(xg)])
            arr[f"ff_{c}"] = bc(cell[m])
            arr[f"g_{c}"] = bc(cell[m & (typ == "GOAL")])
        for zz, nm in ((1, "zo"), (0, "zn"), (-1, "zd")):
            arr[f"s_{nm}"] = bc(np.where(zone == zz)[0])
            arr[f"fo_{nm}"] = bc(np.where(fo == zz)[0])
        c = np.array(cross, int).reshape(-1, 3)
        for nm, a, b in (("exit_h", -1, 0), ("entry_h", 0, 1), ("exit_a", 1, 0), ("entry_a", 0, -1)):
            arr[nm] = bc(c[(c[:, 1] == a) & (c[:, 2] == b), 0])
        df = pd.DataFrame({k: np.asarray(a)[keep] for k, a in arr.items()})
        t = st[keep]
        for nm, mat, pp in (("h", hs, pids[side & ~G]), ("a", as_, pids[~side & ~G])):
            r, q = np.where(mat[:, t].T)
            who = pp[q].reshape(-1, 5)
            for j in range(5):
                df[f"{nm}{j}"] = who[:, j]
        df["hg"] = pids[side & G][hg[:, t].argmax(0)]
        df["ag"] = pids[~side & G][ag[:, t].argmax(0)]
        df["home"], df["away"] = h, away
        parts.append(df)
    S = pd.concat(parts, ignore_index=True)
    mean_x = (S.xg_h.sum() + S.xg_a.sum()) / (S.ff_h.sum() + S.ff_a.sum() - S.nox_h.sum() - S.nox_a.sum())
    for c in "ha":                                  # unscored shots get the league mean
        S[f"xg_{c}"] += S[f"nox_{c}"] * mean_x
    goals, raw = S.g_h.sum() + S.g_a.sum(), S.xg_h.sum() + S.xg_a.sum()
    S[["xg_h", "xg_a"]] *= goals / raw
    S = S.drop(columns=["nox_h", "nox_a"])
    for c in S.columns:
        if c in ("home", "away"):
            S[c] = S[c].astype("category")
        elif c.startswith("xg_"):
            S[c] = S[c].astype("float32")
        else:
            S[c] = pd.to_numeric(S[c], downcast="integer") if S[c].dtype.kind == "i" else S[c].astype("int16")
    OUT.mkdir(exist_ok=True)
    S.to_parquet(OUT / f"stints_{season}.parquet", compression="zstd", index=False)
    del qa["cross_gap_s"]
    qa |= {"stints": len(S), "hours": round(S.dur.sum() / 3600), "goals": int(goals),
           "xg_scale": round(goals / raw, 4), "games": int(S.game.nunique()),
           "entries_per_60_team": round((S.entry_h.sum() + S.entry_a.sum()) / 2 / S.dur.sum() * 3600, 2),
           "exits_per_60_team": round((S.exit_h.sum() + S.exit_a.sum()) / 2 / S.dur.sum() * 3600, 2)}
    qa["dir_agree"] = round(qa["dir_votes"][0] / qa.pop("dir_votes")[1], 4)
    with open(OUT / f"qa_{season}.json", "w") as f:
        json.dump(qa, f)
    print(qa, flush=True)


if __name__ == "__main__":
    for y in map(int, sys.argv[1:]):
        build(y)
