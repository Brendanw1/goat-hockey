"""After the verdict, decides nothing. (1) 2026-27 goals whose scoring the league changed after the pull: refetch those games and measure the effect.
(2) The new ranking against plain goals plus first assists. (3) Goals on the ice against xG for the two players."""
from rates import *
import rates, urllib.request, time
out = {}; g = pd.read_parquet(D / "goals.parquet"); q = g[(g.season == 2026) & (g[["home_skaters", "away_skaters"]].min(axis=1) >= 3)]
b = box(["nhl_pid", "goals", "assists", "is_goalie"]); b = b[(b.season == 2026) & (b.game_id // 10_000 % 100 == 2)]; GO = set(b[b.is_goalie.astype(bool)].nhl_pid); full = g[(g.season == 2026) & g.period_type.isin(["REGULAR", "OVERTIME"])]
cnt = lambda c: full[["game_id", *c]].melt("game_id", value_name="pid").dropna().astype({"pid": int}).groupby(["game_id", "pid"]).size(); b = b[~b.is_goalie.astype(bool)].set_index(["game_id", "nhl_pid"]).rename_axis(["game_id", "pid"]); bad = set()
for c, k in ((["event_player_1_id"], "goals"), (["event_player_2_id", "event_player_3_id"], "assists")):
    d = pd.concat([cnt(c).rename("n"), b[k]], axis=1).fillna(0); d = d[(d.n != d[k]) & ~d.index.get_level_values(1).isin(GO)]; out["rows_off_" + k] = len(d); bad |= set(d.index.get_level_values(0))
import pyarrow.parquet as pq
r = pq.read_table(raw(2026), columns=["game_id", "event_idx", "event", "period", "period_time"]).to_pandas(); r = r[r.event == "Goal"].set_index(["game_id", "event_idx"]); fix = []
for i in sorted(bad):
    j = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api-web.nhle.com/v1/gamecenter/{i}/play-by-play", headers={"User-Agent": "Mozilla/5.0"}), timeout=20)); time.sleep(.6)
    now = {(p["periodDescriptor"]["number"], p["timeInPeriod"]): p["details"] for p in j["plays"] if p["typeDescKey"] == "goal"}
    for ix, s in full[full.game_id == i].iterrows():
        e = r.loc[(i, s.event_idx)]; d = now.get((int(e.period), str(e.period_time)))
        if d is None: fix.append((i, s.event_idx, "goal not found now")); continue
        new = [d.get("scoringPlayerId"), d.get("assist1PlayerId"), d.get("assist2PlayerId")]; old = [None if pd.isna(v) else int(v) for v in s[["event_player_1_id", "event_player_2_id", "event_player_3_id"]]]
        if new != old: fix.append((i, s.event_idx, old, new)); g.loc[ix, ["event_player_1_id", "event_player_2_id", "event_player_3_id"]] = [np.nan if v is None else float(v) for v in new]
out["games"], out["goals_changed"] = len(bad), [str(f) for f in fix]; full = g[(g.season == 2026) & g.period_type.isin(["REGULAR", "OVERTIME"])]; d = pd.concat([cnt(["event_player_2_id", "event_player_3_id"]).rename("n"), b.assists], axis=1).fillna(0); d = d[~d.index.get_level_values(1).isin(GO)]; out["assist_rows_off_after"] = int((d.n != d.assists).sum())
E, P = pd.read_parquet(D / "rates_ev.parquet"), pd.read_parquet(D / "rates_pp.parquet"); old = pd.read_parquet(D / "goals.parquet"); g.to_parquet(D / "goals_fixed.parquet", index=False)
real = pd.read_parquet; pd.read_parquet = lambda f, *a, **k: real(D / "goals_fixed.parquet" if str(f).endswith("/goals.parquet") else f, *a, **k); N = frames()["ev"]; pd.read_parquet = real
N["cr"] = N.xG / N["min"] * 60 + xa32(N, 25, .5) / N["min"] * 60; a, c = E.loc[2026], N.loc[2026]; m = a.eq_m >= 250; ra, rc = a[m].groupby("pos").cr32.rank(ascending=False), c[m].groupby("pos").cr.rank(ascending=False); out["rank_change_after_fix"] = {"max": float((ra - rc).abs().max()), "moved": int(((ra - rc).abs() >= 1).sum()), "Draisaitl": float(rc[8477934]), "Crosby": float(rc[8471675])}
E["onoff"] = ((E.G + E.TG) / E.eq_m - (E.teamG - E.G - E.TG) / (E.team_eq - E.eq_m)) * 60; j = pairs(E, (2024, 2025), (500, 250), ["cr32", "ga60", "x60"], ["ga60", "onoff"]); 
for t in ("n_ga60", "n_onoff"): B = boot(j, ["cr32", "ga60"], t); out["new_vs_plain_points_" + t] = {"new": round(rates.r(j, "cr32", t), 4), "plain": round(rates.r(j, "ga60", t), 4), "ci": ci(B[:, 0] - B[:, 1])}
for y in (2025, 2026):
    for i, n in ((8477934, "Draisaitl"), (8471675, "Crosby")): s, p = E.loc[(y, i)], P.loc[(y, i)]; out[f"{n}_{y}"] = {"goals_on_ice": s.G + s.TG, "xg_on_ice": round(s.xG + s["T"], 1), "own_G_minus_xG": round(s.G - s.xG, 2), "pp_G": p.G, "pp_xG": round(p.xG, 2), "pp_A1": p.A1, "pp_min": round(p["min"], 1)}
json.dump(out, open(H / "out/after.json", "w"), indent=1, default=float); print(json.dumps(out, indent=1, default=float))
