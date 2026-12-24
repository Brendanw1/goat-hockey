"""§27 R3/R4: LightGBM with §12 settings, inputs A, B, C. Test season scored once, for A and the chosen one."""
import json, sys
from pathlib import Path
import joblib, lightgbm as lgb, numpy as np, pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LinearRegression
from sklearn.metrics import roc_auc_score
H = Path(__file__).resolve().parent; REPO = H.parents[2]; sys.path[:0] = [str(H), str(REPO/"pipeline")]
import build_xg_suite as X
from rush import is_rush
W = json.load(open(H.parent/"out/r1_r2.json"))["W"]
b = pd.read_parquet(REPO/"staged/2026-12-season-fix/data/xg_features_v65.parquet"); b = b[b.event.isin(["Shot", "Goal"])]
f = pd.read_parquet(H.parent/"data/rush.parquet"); m = b.merge(f, on=["game_id", "event_idx"], how="left").reset_index(drop=True)
for c in ("origin", "how", "last_type"): m[c] = m[c].fillna("none")
m["rush"] = is_rush(m, W); y = m.target.to_numpy(); out = {}
g = m.groupby("target"); leak = {k: g[c].apply(fn).round(4).to_dict() for c, k, fn in (
    ("out_gap", "out_gap missing", lambda s: s.isna().mean()), ("out_gap", "out_gap zero", lambda s: (s == 0).mean()),
    ("last_gap", "last_gap missing", lambda s: s.isna().mean()), ("last_gap", "last_gap zero", lambda s: (s == 0).mean()))}
print(json.dumps(leak, indent=1)); out["leak"] = leak
if max(abs(v[1.0]-v[0.0]) for v in leak.values()) > .05 and "--after-fix" not in sys.argv: sys.exit("LEAK CHECK FAILED: stop")
tr, va, te = (m.season <= 2023).to_numpy(), (m.season == 2024).to_numpy(), (m.season == 2025).to_numpy()
A = X.NUM+X.CAT; B = [c for c in A if c != "rush_v2"]+["rush", "out_gap", "origin", "how"]; C = B+["last_type", "last_own", "last_gap"]; M = {}
for k, fe in (("A", A), ("B", B), ("C", C)):
    L = m[fe].copy()
    for c in fe:
        if not pd.api.types.is_numeric_dtype(L[c]): L[c] = L[c].astype("category")
    mod = lgb.LGBMClassifier(n_estimators=600, learning_rate=.05, num_leaves=31, min_child_samples=200, reg_lambda=1., random_state=9, verbose=-1).fit(L[tr], y[tr])
    pv = mod.predict_proba(L[va])[:, 1]; iso = IsotonicRegression(out_of_bounds="clip").fit(pv, y[va]); M[k] = (mod, L, iso, X.metrics(y[va], pv)); print(k, "2024-25", M[k][3], flush=True)
    out["val_"+k] = M[k][3]
ch = min("BC", key=lambda k: M[k][3]["log_loss"]); out["chosen"] = ch; P = {k: M[k][2].predict(M[k][0].predict_proba(M[k][1][te])[:, 1]) for k in ("A", ch)}; yt = y[te]
for k, p in P.items(): out["test_"+k] = {**X.metrics(yt, p), "slope": float(LinearRegression().fit(p[:, None], yt).coef_[0]), "league_pct": float((p.sum()/yt.sum()-1)*100)}
gm = m.game_id[te].to_numpy(); u, inv = np.unique(gm, return_inverse=True); ix = [np.flatnonzero(inv == i) for i in range(len(u))]; rng = np.random.default_rng(27); D = []
for _ in range(1000):
    s = np.concatenate([ix[i] for i in rng.integers(0, len(u), len(u))]); D.append(roc_auc_score(yt[s], P[ch][s])-roc_auc_score(yt[s], P["A"][s]))
n = out["test_"+ch]; out.update(rows=int(te.sum()), auc_gain=roc_auc_score(yt, P[ch])-roc_auc_score(yt, P["A"]), ci=list(np.percentile(D, [2.5, 97.5])))
out["R3"] = bool(out["ci"][0] > 0); out["R4"] = bool(out["R3"] and n["auc"] >= .7482 and n["brier"] <= .08197 and .9 <= n["slope"] <= 1.1 and abs(n["league_pct"]) <= 5)
imp = pd.Series(M[ch][0].booster_.feature_importance("gain"), M[ch][1].columns); out["gain_share"] = (imp/imp.sum()).round(4).sort_values(ascending=False).to_dict()
r = te & (m["rush"] == 1).to_numpy(); out["on_rush_rows"] = {"n": int(r.sum()), "goals": int(y[r].sum()), **{k: float(p[r[te]].sum()) for k, p in P.items()}}
print(json.dumps(out, indent=1)); json.dump(out, open(H.parent/"out/r3_r4.json", "w"), indent=1); d = H.parent/"models"/ch; d.mkdir(exist_ok=True, parents=True)
M[ch][0].booster_.save_model(str(d/"model.txt")); joblib.dump({"iso": M[ch][2], "feats": list(M[ch][1].columns), "W": W, "cat_dtypes": {c: list(M[ch][1][c].cat.categories) for c in M[ch][1] if str(M[ch][1][c].dtype) == "category"}}, d/"model.joblib")
