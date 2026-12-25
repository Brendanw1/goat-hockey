"""§33 V1: the power-play shot model. Fitted to 2023-24, calibrated and chosen on 2024-25, tested once on 2026-27."""
from common import *
import lightgbm as lgb, joblib
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
p = pd.read_parquet(H / "data/pp_raw.parquet"); NUM = ["dist", "angle", "time_since_prev", "rebound", "flurry_pos", "puck_travel_ft", "time_into_shift_s"]; CAT = ["shot_type", "prev_event", "man"]
tr, va = p.season <= 2023, p.season == 2024; y = p.target.to_numpy(); cats = {c: sorted(p[c][tr].unique()) for c in CAT}
X = p[NUM + CAT].copy()
for c in CAT: X[c] = pd.Categorical(X[c], categories=cats[c])
T = lgb.LGBMClassifier(n_estimators=200, learning_rate=.05, num_leaves=15, min_child_samples=200, reg_lambda=1., random_state=9, verbose=-1).fit(X[tr], y[tr])
Z = pd.concat([p[["dist", "angle"]], p.dist ** 2 / 100, pd.get_dummies(p.shot_type).astype(float)], axis=1).to_numpy(float); S = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(Z[tr], y[tr])
P = {"T": T.predict_proba(X)[:, 1], "S": S.predict_proba(Z)[:, 1]}; ll = {k: log_loss(y[va], v[va]) for k, v in P.items()}; ch = "T" if ll["T"] <= ll["S"] - .0003 else "S"
iso = {k: IsotonicRegression(out_of_bounds="clip").fit(v[va], y[va]) for k, v in P.items()}; Q = {k: np.clip(iso[k].predict(v), 1e-4, 1 - 1e-4) for k, v in P.items()}
r = {"val_log_loss_raw": ll, "chosen": ch}
for s in (2025, 2026):
    d = ((p.season == s) & p.regular).to_numpy(); r[s] = {"shots": int(d.sum()), "goals": int(y[d].sum()), **{k: {"auc": roc_auc_score(y[d], q[d]), "log_loss": log_loss(y[d], q[d]), "total_pct": float((q[d].sum() / y[d].sum() - 1) * 100), "slope": float(LinearRegression().fit(q[d][:, None], y[d]).coef_[0])} for k, q in Q.items()}}
t = r[2026][ch]; r["V1"] = bool(t["auc"] >= .62 and t["log_loss"] <= r[2026]["S"]["log_loss"] + .001 and abs(t["total_pct"]) <= 10)
r["gain"] = dict(sorted(zip(NUM + CAT, (T.booster_.feature_importance("gain") / T.booster_.feature_importance("gain").sum()).round(3).tolist()), key=lambda t: -t[1]))
p["xg"] = Q[ch]; p.to_parquet(H / "data/pp.parquet", index=False); (H / "models").mkdir(exist_ok=True); joblib.dump({"T": T, "S": S, "iso": iso, "chosen": ch, "num": NUM, "cat": CAT, "cats": cats, "dummies": sorted(p.shot_type.unique())}, H / "models/pp_xg.joblib")
print(json.dumps(r, indent=1)); json.dump(r, open(H / "out/pp_model.json", "w"), indent=1)
