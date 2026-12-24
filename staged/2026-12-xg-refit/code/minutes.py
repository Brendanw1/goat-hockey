"""Regular-season minutes by state for each player: all, equal strength, five on five.
Equal strength uses the same rule as the model's shots: both sides have the same number of skaters."""
import sys
from common import *
def run(season):
    box = pd.read_parquet(MART / "box_player_game.parquet", filters=[("season", "==", season)])
    box = box[box.game_id // 10_000 % 100 == 2]
    goalies = set(box.loc[box.is_goalie.astype(bool), "nhl_pid"].astype(int))
    club = box.groupby("game_id").team.unique().to_dict()
    sh = shifts(season); sh = sh[sh.game_id // 10_000 % 100 == 2]
    out = []
    for g, d in sh.groupby("game_id"):
        d = d[d.team.isin(club.get(g, []))]   # one 2025-26 chart also carries another game's rows
        T = 1200 * int(d.period.max()); pids = np.sort(d.pid.unique()); ix = {p: i for i, p in enumerate(pids)}
        M = np.zeros((len(pids), T), bool); teams = d.team.unique()
        if len(teams) != 2: print("teams", g, teams); continue
        side = d.groupby("pid").team.first().reindex(pids).to_numpy() == teams[0]; G = np.array([p in goalies for p in pids])
        for p, per, a, b in zip(d.pid, d.period, d.start_s, d.end_s): M[ix[p], (per-1)*1200 + a:(per-1)*1200 + min(b, 1200)] = True
        a, b = M[side & ~G].sum(0), M[~side & ~G].sum(0); eq = (a == b) & (a >= 3); five = (a == 5) & (b == 5)
        ga, gb = M[side & G].sum(0), M[~side & G].sum(0); fv = five & (ga == 1) & (gb == 1)
        out.append(pd.DataFrame({"game_id": g, "pid": pids, "goalie": G, "all_s": M.sum(1), "eq_s": (M & eq).sum(1), "f5_s": (M & fv).sum(1)}))
    m = pd.concat(out); m["season"] = season; m.to_parquet(H / f"data/minutes_game_{season}.parquet", index=False)
    t = m.groupby("pid")[["all_s", "eq_s", "f5_s"]].sum() / 60; t["gp"] = m.groupby("pid").size()
    b = box.groupby("nhl_pid").agg(box=("toi_s", "sum"), goalie=("is_goalie", "max")); b["box"] /= 60
    t = t.join(b); s = t[~t.goalie.astype(bool) & (t.box >= 200)]; gap = (s.all_s / s.box - 1).abs()
    print(season, "games", m.game_id.nunique(), "| Y3 players", len(s), "within 1%:", round((gap <= .01).mean(), 4), "worst", gap.nlargest(3).round(4).to_dict())
    if season == 2025:
        st = pd.read_parquet(R / "staged/2026-12-season-fix/data/stints_2025.parquet"); st = st[st.game // 10_000 % 100 == 2]
        c = [f"{x}{i}" for x in "ha" for i in range(5)]; q = pd.concat([st.groupby(k).dur.sum().rename_axis("pid") for k in c]).groupby("pid").sum() / 60
        j = s.join(q.rename("st")).dropna(); print("Y4 r", round(j.f5_s.corr(j.st), 6), "median gap", round((j.f5_s / j.st - 1).abs().median(), 6), "n", len(j))
    print("  equal-strength share of time:", round(s.eq_s.sum() / s.all_s.sum(), 3), "range", (s.eq_s / s.all_s).quantile([.05, .95]).round(3).tolist())
for y in map(int, sys.argv[1:]): run(y)
