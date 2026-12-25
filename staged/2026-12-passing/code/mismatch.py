"""Every skater-game where first plus second assists, or power-play goals, differ from the box table, looked up in the league's game log."""
from common import *
import urllib.request, time
g = pd.read_parquet(H / "data/goals.parquet"); g = g[(g.season >= 2025) & (g[["home_skaters", "away_skaters"]].min(axis=1) >= 3)]
b = box(["nhl_pid", "name", "assists", "pp_goals", "is_goalie"]); b = b[(b.game_id // 10_000 % 100 == 2) & (b.season >= 2025)]; GO = set(b[b.is_goalie.astype(bool)].nhl_pid); b = b[~b.is_goalie.astype(bool)].set_index(["season", "game_id", "nhl_pid"])
a = pd.concat([g[["season", "game_id", c]].dropna().rename(columns={c: "pid"}) for c in ("event_player_2_id", "event_player_3_id")]).astype(int); a = a[~a.pid.isin(GO)].groupby(["season", "game_id", "pid"]).size()
home = g.event_team_abbr == g.home_abbr; own, opp = np.where(home, g.home_skaters, g.away_skaters), np.where(home, g.away_skaters, g.home_skaters); p = g[(own > opp) & (opp <= 4)].astype({"event_player_1_id": int}).groupby(["season", "game_id", "event_player_1_id"]).size()
rows, log = [], {}
for nm, x, col, key in (("assists", a, "assists", "assists"), ("pp goals", p, "pp_goals", "powerPlayGoals")):
    d = pd.concat([x.rename("pbp").rename_axis(["season", "game_id", "nhl_pid"]), b[col].rename("box")], axis=1).fillna(0); d = d[d.pbp != d.box]
    for (y, i, k), r in d.iterrows():
        if (y, k) not in log: log[(y, k)] = {q["gameId"]: q for q in json.load(urllib.request.urlopen(urllib.request.Request(f"https://api-web.nhle.com/v1/player/{k}/game-log/{y}{y+1}/2", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["gameLog"]}; time.sleep(.6)
        rows.append((nm, y, i, k, b.name.get((y, i, k)), int(r.pbp), int(r.box), log[(y, k)].get(i, {}).get(key)))
t = pd.DataFrame(rows, columns=["what", "season", "game", "pid", "name", "play_by_play", "box_table", "league_log"]); t.to_csv(H / "out/mismatch.csv", index=False); print(t.to_string())
print(t.assign(pbp_right=t.play_by_play == t.league_log, box_right=t.box_table == t.league_log).groupby(["what", "season"])[["pbp_right", "box_right"]].agg(["sum", "size"]))
