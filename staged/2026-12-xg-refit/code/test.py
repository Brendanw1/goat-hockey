"""§31: the one test on 2026-27, plus the repeat on 2025-26. Writes scored shots for the rankings."""
from common import *
import joblib, lightgbm as lgb, hashlib
from sklearn.linear_model import LinearRegression
from sklearn.metrics import log_loss, roc_auc_score, brier_score_loss
f = pd.read_parquet(H / "data/xg_features_v66.parquet"); f = f[f.event.isin(["Shot", "Goal"]) & (f.season >= 2025)].reset_index(drop=True)
ch = json.load(open(H / "out/fit.json"))["chosen"]; ROOTS = {"L": R / "hockey_mart/models/xg_suite/XG-G", "A": H / "models/A", "B": H / "models/B"}
for k, d in ROOTS.items():
    a = joblib.load(d / "model.joblib"); X = f[a["feats"]].copy()
    for c, v in a["cat_dtypes"].items(): X[c] = pd.Categorical(X[c], categories=v)
    f[f"xg_{k}"] = np.clip(a["iso"].predict(lgb.Booster(model_file=str(d / "model.txt")).predict(X)), 1e-4, 1 - 1e-4)
f.to_parquet(H / "data/scored.parquet", index=False)
def m(y, p): return {"auc": roc_auc_score(y, p), "log_loss": log_loss(y, p), "brier": brier_score_loss(y, p), "slope": float(LinearRegression().fit(p[:, None], y).coef_[0]), "total_pct": float((p.sum() / y.sum() - 1) * 100)}
r = {"chosen": ch}
for s in (2026, 2025):
    d = f[(f.season == s) & (f.empty_true == 0)]; y = d.target.to_numpy(); r[s] = {"games": int(d.game_id.nunique()), "shots": len(d), "goals": int(y.sum()), **{k: m(y, d[f"xg_{k}"].to_numpy()) for k in ROOTS}}
    rng = np.random.default_rng(31); gid = d.game_id.to_numpy(); u, inv = np.unique(gid, return_inverse=True); rows = [np.where(inv == i)[0] for i in range(len(u))]; P = {k: d[f"xg_{k}"].to_numpy() for k in ROOTS}; B = {k: [] for k in ("A", "B")}
    for _ in range(2000):
        ix = np.concatenate([rows[i] for i in rng.integers(0, len(u), len(u))]); yy = y[ix]; la, ll = roc_auc_score(yy, P["L"][ix]), log_loss(yy, P["L"][ix])
        for k in B: B[k].append((roc_auc_score(yy, P[k][ix]) - la, log_loss(yy, P[k][ix]) - ll))
    for k in B: q = np.percentile(np.array(B[k]), [2.5, 97.5], axis=0); r[s][f"{k}_vs_L"] = {"auc_ci": q[:, 0].tolist(), "ll_ci": q[:, 1].tolist()}
c, t = r[2026][ch], r[2026][f"{ch}_vs_L"]
r["Y1"] = c["auc"] >= .70 and .9 <= c["slope"] <= 1.1 and abs(c["total_pct"]) <= 5; r["Y2"] = t["auc_ci"][0] > -.003 and t["ll_ci"][1] < .0010; r["better"] = t["auc_ci"][0] > 0
print(json.dumps(r, indent=1)); json.dump(r, open(H / "out/test.json", "w"), indent=1)
