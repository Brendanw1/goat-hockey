"""Copy shots from 2025-26 on and minutes to where the site builder reads them. The §31 model failed Y2, so no model is copied."""
from common import *
import pyarrow.parquet as pq
f = pd.read_parquet(H / "data/xg_features_v66.parquet"); f = f[f.season >= 2025]
raw = {2025: R / "hockey_mart/data/external/fastRhockey-nhl-v2/play_by_play_2026.parquet", 2026: H / "data/play_by_play_2027.parquet"}
day = pd.concat([pq.read_table(p, columns=["game_id", "game_date"]).to_pandas() for p in raw.values()]).drop_duplicates("game_id")
day["game_date"] = day.game_date.astype(str).str[:10]; day["game_id"] = day.game_id.astype("int64")
n = len(f); f = f.merge(day, on="game_id"); assert len(f) == n
f.drop(columns=[c for c in f if "_on_" in c]).to_parquet(MART / "xg_shots_v66.parquet", index=False)
pd.concat([pd.read_parquet(H / f"data/minutes_game_{y}.parquet") for y in (2025, 2026)]).to_parquet(MART / "player_minutes.parquet", index=False)
print("written", n)
