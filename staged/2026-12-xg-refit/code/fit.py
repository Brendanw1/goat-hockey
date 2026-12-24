"""§31: fit A and B, choose on 2024-25, save. Does not read 2026-27 labels."""
from common import *
import joblib, lightgbm as lgb
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import log_loss, roc_auc_score, brier_score_loss
f = pd.read_parquet(H / "data/xg_features_v66.parquet"); f = f[f.event.isin(["Shot", "Goal"]) & (f.season <= 2024)].reset_index(drop=True)
NUM = ["dist", "angle", "time_since_prev", "empty_net", "rebound", "is_pp", "is_sh", "flurry_pos", "puck_travel_ft", "rush_v2", "time_into_shift_s"]; CAT = ["shot_type", "prev_event", "strength", "era"]
drop = {"empty_net", "is_pp", "is_sh", "strength", "rush_v2"}
SPEC = {"A": (NUM, CAT, np.ones(len(f), bool)), "B": ([c for c in NUM if c not in drop], [c for c in CAT if c not in drop], (f.empty_true == 0).to_numpy())}
y = f.target.to_numpy(); tr, va = (f.season <= 2023).to_numpy(), (f.season == 2024).to_numpy(); score = va & (f.empty_true == 0).to_numpy(); val = {}
for k, (num, cat, use) in SPEC.items():
    L = f[num + cat].copy(); cats = {c: sorted(L[c].unique()) for c in cat}
    for c in cat: L[c] = pd.Categorical(L[c], categories=cats[c])
    m = lgb.LGBMClassifier(n_estimators=600, learning_rate=.05, num_leaves=31, min_child_samples=200, reg_lambda=1., random_state=9, verbose=-1).fit(L[tr & use], y[tr & use], categorical_feature="auto")
    p = m.predict_proba(L)[:, 1]; iso = IsotonicRegression(out_of_bounds="clip").fit(p[va & use], y[va & use])
    o = H / f"models/{k}"; o.mkdir(parents=True, exist_ok=True); m.booster_.save_model(str(o / "model.txt")); joblib.dump({"iso": iso, "feats": num + cat, "cat_dtypes": cats}, o / "model.joblib")
    val[k] = {"train": int((tr & use).sum()), "val_rows": int(score.sum()), "log_loss": log_loss(y[score], p[score]), "auc": roc_auc_score(y[score], p[score]), "brier": brier_score_loss(y[score], p[score]),
              "gain": dict(sorted(zip(num + cat, (m.booster_.feature_importance("gain") / m.booster_.feature_importance("gain").sum()).round(4).tolist()), key=lambda t: -t[1]))}
val["chosen"] = "B" if val["B"]["log_loss"] <= val["A"]["log_loss"] + .0003 else "A"
print(json.dumps(val, indent=1)); json.dump(val, open(H / "out/fit.json", "w"), indent=1)
