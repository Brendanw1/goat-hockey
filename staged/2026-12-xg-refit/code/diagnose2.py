"""Descriptive, after the verdict, on 2025-26 only (2026-27 is left alone): which data difference carries the live model's lead."""
from common import *
import lightgbm as lgb
from sklearn.metrics import roc_auc_score
o = pd.read_parquet(MART / "xg_features_v65.parquet"); o = o[o.event.isin(["Shot", "Goal"])].reset_index(drop=True)
n = pd.read_parquet(H / "data/xg_features_v66.parquet"); n = n[n.event.isin(["Shot", "Goal"]) & (n.season <= 2025)].reset_index(drop=True)
a, b = set(o[o.season == 2017].game_id), set(o[o.season == 2018].game_id); print("tag 2017 / 2018 games", len(a), len(b), "shared", len(a & b))
NUM = ["dist", "angle", "time_since_prev", "empty_net", "rebound", "is_pp", "is_sh", "flurry_pos", "puck_travel_ft", "rush_v2", "time_into_shift_s"]; CAT = ["shot_type", "prev_event", "strength", "era"]
o["true"] = o.game_id.astype("int64") // 1_000_000
j = o.drop_duplicates(["game_id", "event_idx"]).merge(n, on=["game_id", "event_idx"], suffixes=("", "_n"))
print("shared shots", len(j), "share of values that differ, by input and season:")
print(pd.DataFrame({c: ((j[c] != j[c + "_n"]) & ~(j[c].isna() & j[c + "_n"].isna())).groupby(j.true).mean().round(4) for c in NUM + CAT + ["target"]}).to_string())
test = n[(n.season == 2025) & (n.empty_true == 0)]
def fit(d, tag):
    X = d[NUM + CAT].copy(); T = test[NUM + CAT].copy()
    for c in CAT: v = sorted(n[c].unique()); X[c] = pd.Categorical(X[c], categories=v); T[c] = pd.Categorical(T[c], categories=v)
    m = lgb.LGBMClassifier(n_estimators=600, learning_rate=.05, num_leaves=31, min_child_samples=200, reg_lambda=1., random_state=9, verbose=-1).fit(X, d.target)
    r = roc_auc_score(test.target, m.predict_proba(T)[:, 1]); print(f"{tag:46s} rows {len(d):7d}  AUC on 2025-26 {r:.4f}", flush=True); return r
A = n[n.season <= 2023]; r = {}
r["corrected"] = fit(A, "corrected seasons (model A)")
r["old"] = fit(o[o.season <= 2023], "old table, retrained")
r["no2013"] = fit(A[A.season != 2013], "corrected, without 2013-14")
r["dup2018"] = fit(pd.concat([A, A[A.season == 2018]]), "corrected, 2018-19 twice")
r["both"] = fit(pd.concat([A[A.season != 2013], A[A.season == 2018]]), "corrected, both")
for y in (2011, 2015, 2017, 2020, 2022): r[f"no{y}"] = fit(A[A.season != y], f"corrected, without {y}-{y-1999}")
r["plus2024"] = fit(n[n.season <= 2024], "corrected, 2024-25 added")
r["recent"] = fit(A[A.season >= 2018], "corrected, 2018-19 on only")
json.dump(r, open(H / "out/diagnose2.json", "w"), indent=1)
