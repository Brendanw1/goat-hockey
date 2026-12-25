"""§34 table: one row per teammate on the ice for each shot on goal, with the shot, the event before it and the two players."""
from common import *
import pyarrow.parquet as pq
D = H / "data"; F = ["dist", "angle", "ny", "shot_type", "rebound", "flurry_pos", "puck_travel_ft", "rush_v2", "time_into_shift_s"]
v = pd.read_parquet(XG / "data/xg_features_v66.parquet", columns=["game_id", "event_idx", *F]); ev = pd.read_parquet(D / "ev.parquet").merge(v, on=["game_id", "event_idx"], how="left", validate="1:1"); ev["man"] = "EV"
sys.path.insert(0, str(H / "code")); pp = pd.read_parquet(D / "pp.parquet"); pp = pp[pp.regular]
B = box(["nhl_pid", "pos", "is_goalie"]); B = B[~B.is_goalie.astype(bool)]; POS = B.groupby(["season", "nhl_pid"]).pos.agg(lambda p: p.mode().iloc[0]).rename("pos")
ON = SIDES["home"] + SIDES["away"]
def table(s, name):
    s = s.reset_index(drop=True); s["sid"] = np.arange(len(s)); s = s[s.event_player_1_id.notna()]; s["shooter"] = s.event_player_1_id.astype(int); out = []
    own = s.groupby(["season", "shooter"]).agg(ud=("dist", "mean"), uy=("ny", "mean"), n=("sid", "size")); gp = pd.concat(pd.read_parquet(D / f"min_{y}.parquet", columns=["season", "pid", "game_id"]) for y in range(2010, 2027)).groupby(["season", "pid"]).size(); own["spg"] = own.n / gp.reindex(own.index).to_numpy()
    own = own[["ud", "uy", "spg"]]; own = own.where(own.spg.notna())
    for y, d in s.groupby("season"):
        have = set(pq.ParquetFile(raw(y)).schema.names); r = pq.read_table(raw(y), columns=["game_id", "event_idx", "event", "period", "game_seconds", "event_team_abbr", "event_player_1_id", "event_player_2_id"]).to_pandas()
        a1 = r[r.event == "Goal"][["game_id", "event_idx", "event_player_2_id"]].rename(columns={"event_player_2_id": "a1"})
        r = r[~r.event.isin(["Change", "Stoppage", "Period Start", "Period End", "Game End", "Delayed Penalty"])].sort_values(["game_id", "period", "game_seconds", "event_idx"]); g = r.groupby(["game_id", "period"])
        r["pe"], r["pt"], r["pp1"], r["gap"] = g.event.shift(1).fillna("none"), g.event_team_abbr.shift(1), g.event_player_1_id.shift(1), (r.game_seconds - g.game_seconds.shift(1)).clip(upper=60).fillna(60)
        d = d.merge(r[["game_id", "event_idx", "pe", "pt", "pp1", "gap"]], on=["game_id", "event_idx"], how="left").merge(a1, on=["game_id", "event_idx"], how="left")
        home = (d.event_team_abbr == d.home_abbr).to_numpy(); h = d.reindex(columns=SIDES["home"]).to_numpy(float); a = d.reindex(columns=SIDES["away"]).to_numpy(float); ids = np.where(home[:, None], h, a)
        i, j = np.where(~np.isnan(ids)); c = d.iloc[i].drop(columns=[k for k in ON if k in d]).reset_index(drop=True); c["cand"] = ids[i, j].astype(int); c = c[c.cand != c.shooter].drop_duplicates(["sid", "cand"])
        p = POS.loc[y]; c["cpos"] = c.cand.map(p); c = c[c.cpos.notna()]; c["spos"] = c.shooter.map(p).fillna("C"); o = own.loc[y]
        for k in o: c["c_" + k], c["s_" + k] = c.cand.map(o[k]), c.shooter.map(o[k])
        c["prev_own"] = (c.pt == c.event_team_abbr).astype(int); c["prev_cand"] = (c.pp1 == c.cand).astype(int); c["prev_shooter"] = (c.pp1 == c.shooter).astype(int)
        c["side_gap"] = c.c_uy - c.ny; c["y"] = ((c.a1 == c.cand) & (c.target == 1)).astype(int)
        out.append(c[["season", "game_id", "sid", "event_idx", "target", "xg", "event_team_abbr", "shooter", "cand", "y", "cpos", "spos", "man", *F, "pe", "gap", "prev_own", "prev_cand", "prev_shooter", *[f"{u}_{k}" for u in "cs" for k in ("ud", "uy", "spg")], "side_gap"]])
        print(name, y, "shots", len(d), "rows", len(c), "goals with the passer among the rows", int(c.y.sum()), "of", int(((d.target == 1) & d.a1.notna()).sum()), flush=True)
    t = pd.concat(out, ignore_index=True); f = t.select_dtypes("float64").columns; t[f] = t[f].astype("float32"); t.to_parquet(D / f"cand_{name}.parquet", index=False)
table(ev, "ev"); table(pp, "pp")
