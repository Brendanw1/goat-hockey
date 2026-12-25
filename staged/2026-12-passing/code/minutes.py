"""Seconds per skater and game: all, equal strength, power play, plus his club's seconds in each state.
Power play: more skaters than the other side, and the other side has four or fewer (so 6-on-5 with a pulled goalie is not one)."""
from common import *
B = box(["nhl_pid", "is_goalie", "team"]); B = B[B.game_id // 10_000 % 100 == 2]
for y in (map(int, sys.argv[1:]) if len(sys.argv) > 1 else range(2010, 2027)):
    b = B[B.season == y]; goalies = set(b.loc[b.is_goalie.astype(bool), "nhl_pid"].astype(int)); club = b.groupby("game_id").team.unique().to_dict()
    sh = shifts(y); sh = sh[sh.game_id // 10_000 % 100 == 2]; out, skip = [], 0
    for g, d in sh.groupby("game_id"):
        if g in club: d = d[d.team.isin(club[g])]
        teams = d.team.unique()
        if len(teams) != 2: skip += 1; continue
        T = 1200 * int(d.period.max()); pids = np.sort(d.pid.unique()); M = np.zeros((len(pids), T), bool)
        side = d.groupby("pid").team.first().reindex(pids).to_numpy() == teams[0]; G = np.array([p in goalies for p in pids]); ix = np.searchsorted(pids, d.pid)
        for i, per, s, e in zip(ix, d.period.astype(int), d.start_s.astype(int), d.end_s.astype(int)): M[i, (per-1)*1200 + s:(per-1)*1200 + min(e, 1200)] = True
        a, c = M[side & ~G].sum(0), M[~side & ~G].sum(0); eq = (a == c) & (a >= 3); pa, pc = (a > c) & (c <= 4) & (c >= 3), (c > a) & (a <= 4) & (a >= 3)
        pp = np.where(side, (M & pa).sum(1), (M & pc).sum(1))
        out.append(pd.DataFrame({"game_id": g, "pid": pids, "all_s": M.sum(1), "eq_s": (M & eq).sum(1), "pp_s": pp, "team_eq": eq.sum(), "team_pp": np.where(side, pa.sum(), pc.sum())})[~G])
    m = pd.concat(out); m["season"] = y; m.to_parquet(H / f"data/min_{y}.parquet", index=False); print(y, m.game_id.nunique(), "of", b.game_id.nunique(), "skipped", skip, flush=True)
    if y >= 2025:
        o = pd.read_parquet(XG / f"data/minutes_game_{y}.parquet"); j = m.merge(o, on=["game_id", "pid"], how="outer", suffixes=("", "_o"), indicator=True); j = j[~j.goalie.fillna(False).astype(bool)]
        print("  against the published minutes: rows only in one", int((j._merge != "both").sum()), "equal-strength cells that differ", int((j.eq_s != j.eq_s_o).sum()))
