"""2026-27 shot features from the same code as the corrected table, plus three columns for all seasons:
true empty net (the goalie the shot is aimed at has been pulled), the goalie's id, and regular season or not."""
from common import *
import hockey_features as hf, pyarrow.parquet as pq
D = H / "data"
pd.concat([shifts(2025), shifts(2026)]).to_parquet(D / "shifts.parquet", index=False)
hf.MART = D; hf.EXT = EXT = R / "hockey_mart/data/external/fastRhockey-nhl-v2"; hf.SEASON_FILES = [(2025, "play_by_play_2026.parquet"), (2026, "play_by_play_2027.parquet")]
raw = lambda y: (D if y == 2026 else EXT) / f"play_by_play_{y+1}.parquet"
def load(y, cols):
    have = set(pq.ParquetFile(raw(y)).schema.names)
    d = pq.read_table(raw(y), columns=[c for c in dict.fromkeys([*cols, "event", "game_id"]) if c in have]).to_pandas()
    d = d[d.event != "Change"].reset_index(drop=True); assert set(d.game_id.astype("int64") // 1_000_000) == {y}; d["season"] = y; return d
hf.load_season = load
new = hf.build_all()
old = pd.read_parquet(R / "staged/2026-12-season-fix/data/xg_features_v65.parquet")
a, b = new[new.season == 2025].reset_index(drop=True), old[old.season == 2025].reset_index(drop=True)
cols = ["game_id", "event_idx", "dist", "angle", "time_since_prev", "empty_net", "rebound", "flurry_pos", "puck_travel_ft", "rush_v2", "time_into_shift_s", "shot_type", "prev_event", "target"]
assert len(a) == len(b); print("2025-26 rebuilt, cells that differ:", {c: int(((a[c] != b[c]) & ~(a[c].isna() & b[c].isna())).sum()) for c in cols})
full = pd.concat([old, new[new.season == 2026]], ignore_index=True)
home = full.event_team_abbr == full.home_abbr
full["empty_true"] = 1 - np.where(home, full.away_goalie_in.fillna(1), full.home_goalie_in.fillna(1))
full["regular"] = full.game_id // 10_000 % 100 == 2
g = []
for y in range(2010, 2027):
    d = pq.read_table(raw(y), columns=["game_id", "event_idx", "event", "event_goalie_id"]).to_pandas(); d = d[d.event.isin(["Shot", "Goal"])].dropna(subset=["event_goalie_id"])
    g.append(d[["game_id", "event_idx", "event_goalie_id"]].astype("int64").drop_duplicates(["game_id", "event_idx"]))
n = len(full); full = full.merge(pd.concat(g), on=["game_id", "event_idx"], how="left"); assert len(full) == n
full.to_parquet(D / "xg_features_v66.parquet", index=False)
s = full[full.event.isin(["Shot", "Goal"])]
print(s.groupby("season").agg(shots=("target", "size"), goals=("target", "sum"), tis=("time_into_shift_s", lambda x: round(x.notna().mean(), 3)), empty=("empty_true", "sum"), flag=("empty_net", "sum"), goalie=("event_goalie_id", lambda x: round(x.notna().mean(), 3))).tail(4))
print("empty-net rows, all seasons:", int(s.empty_true.sum()), "scored", s[s.empty_true == 1].target.mean(), "| old flag:", int(s.empty_net.sum()), "scored", round(s[s.empty_net == 1].target.mean(), 3))
