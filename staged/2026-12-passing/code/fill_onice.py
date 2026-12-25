"""§35 repair 2: fill empty on-ice lists from the shift charts, for shots and for goals."""
from common import *
D = H / "data"; T = {n: pd.read_parquet(D / f"{n}.parquet") for n in ("ev", "pp", "goals")}
B = box(["nhl_pid", "team", "is_goalie"]); G = B[B.is_goalie.astype(bool)].groupby("season").nhl_pid.agg(set)
clock = []
import pyarrow.parquet as pq
need = {n: t[t[SIDES["home"][0]].isna() | t[SIDES["away"][0]].isna()] for n, t in T.items()}; need["goals"] = need["goals"][need["goals"].period_type.isin(["REGULAR", "OVERTIME"])]
for y in sorted(set().union(*[set(t.season) for t in need.values()])):
    r = pq.read_table(raw(y), columns=["game_id", "event_idx", "event", "period", "period_time"]).to_pandas(); r = r[r.event.isin(["Shot", "Goal"])].set_index(["game_id", "event_idx"]); sh = shifts(y); sh = sh[~sh.pid.isin(G[y])]; sh = dict(list(sh[sh.game_id.isin(set().union(*[set(t[t.season == y].game_id) for t in need.values()]))].groupby(["game_id", "period"])))
    for n, t in need.items():
        for i, s in t[t.season == y].iterrows():
            e = r.loc[(s.game_id, s.event_idx)]; m, c = map(int, str(e.period_time).split(":")); c += 60 * m; d = sh.get((s.game_id, e.period)); ab = {s.home_abbr}
            if d is None: clock.append((n, y, 0)); continue
            d = d[(d.start_s < c) & (d.end_s >= c)]; ok = 0
            for side in ("home", "away"):
                p = d[(d.team == s.home_abbr) == (side == "home")].pid.unique()[:7]
                if len(p) and len(p) <= 6:
                    T[n].loc[i, SIDES[side]] = np.r_[p.astype(float), np.full(7 - len(p), np.nan)]; ok += 1
            clock.append((n, y, ok))
c = pd.DataFrame(clock, columns=["table", "season", "sides"]); print(c.groupby(["table", "season", "sides"]).size().unstack(fill_value=0).to_string())
for n, t in T.items(): t.to_parquet(D / f"{n}.parquet", index=False)
