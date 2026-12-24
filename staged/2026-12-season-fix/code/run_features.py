"""Part A: rebuild the feature mart from the corrected files and compare with the live one."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import hockey_features as F
REPO = H.parents[2]; F.MART = REPO / "hockey_mart/data/mart"; F.EXT = REPO / "hockey_mart/data/external/fastRhockey-nhl-v2"
b = F.build_all(); b["game_id"] = b.game_id.astype("int64")
F.reproduction_checks(b)
sys.path.insert(1, str(REPO / "pipeline"))
from build_rapm_diag import response_v1
b["xg_v1"] = response_v1(b)
b.to_parquet(H.parent / "data/xg_features_v65.parquet", index=False)
old = pd.read_parquet(F.MART / "xg_features_v65.parquet"); old["game_id"] = old.game_id.astype("int64")
on = lambda d: d[d.event.isin(["Shot", "Goal"])]
g = b.groupby("season").game_id.agg(["nunique", "min", "max"]); print(g)
d1 = bool(((b.game_id // 1_000_000) == b.season).all() and len(g) == 16 and 2013 in g.index)
o = on(old).drop_duplicates(["game_id", "event_idx"]); n = on(b)
m = o.merge(n, on=["game_id", "event_idx"], how="left", suffixes=("_o", "_n"), indicator=True)
f = m[m._merge == "both"]
r = {"D1": d1, "rows_old_unique": len(o), "found": float((m._merge == "both").mean()), "missing_by_season": m[m._merge != "both"].game_id.floordiv(1_000_000).value_counts().to_dict(),
     "dist_equal": float(np.isclose(f.dist_o, f.dist_n, atol=1e-6).mean()), "rebound_equal": float((f.rebound_o == f.rebound_n).mean()),
     "travel_equal": float((np.isclose(f.puck_travel_ft_o, f.puck_travel_ft_n, atol=1e-6) | (f.puck_travel_ft_o.isna() & f.puck_travel_ft_n.isna())).mean()),
     "era_changed": float((f.era_o != f.era_n).mean()), "xg_v1_r": float(f.xg_v1_o.corr(f.xg_v1_n)), "onnet_old": len(on(old)), "onnet_new": len(n), "games_new": int(n.game_id.nunique()),
     "live_dup_rows": int(on(old).duplicated(["game_id", "event_idx"]).sum())}
r["D2"] = r["found"] >= .995 and r["dist_equal"] >= .995
print(json.dumps(r, indent=1, default=str)); json.dump(r, open(H.parent / "out/features_gate.json", "w"), indent=1, default=str)
