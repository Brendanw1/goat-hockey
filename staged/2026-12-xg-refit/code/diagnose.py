"""After the §31 verdict, descriptive only: what the live model was trained on, and the shape of its small lead."""
from common import *
from sklearn.metrics import roc_auc_score, log_loss
o = pd.read_parquet(MART / "xg_features_v65.parquet", columns=["season", "game_id", "event", "target"]); o = o[o.event.isin(["Shot", "Goal"])]; o["true"] = o.game_id.astype("int64") // 1_000_000
t = o.groupby(["season", "true"]).size().rename("shots").reset_index(); print(t[t.season != t.true].to_string()); print(t.to_string())
tr = o[o.season <= 2023]; print("live training shots", len(tr), "distinct", len(tr.drop_duplicates()), "| true seasons:", sorted(tr.true.unique()))
s = pd.read_parquet(H / "data/scored.parquet"); s = s[(s.season == 2026) & (s.empty_true == 0)]
print("correlation live / repaired, per shot:", round(s.xg_L.corr(s.xg_B), 4))
s["month"] = s.game_id % 1_000_000 // 1 - 20000; s["third"] = pd.cut(s.month, [0, 200, 400, 600], labels=["1-200", "201-400", "401-600"])
for k, d in s.groupby("third"): print(k, {m: (round(roc_auc_score(d.target, d[f"xg_{m}"]), 4), round(log_loss(d.target, d[f"xg_{m}"]), 4), round(d[f"xg_{m}"].sum() / d.target.sum(), 3)) for m in "LAB"})
