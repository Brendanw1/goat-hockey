"""§34: chance that each teammate on the ice made the last pass, given the shot scores. Learned from goals only.
Seasons to 2023-24 are scored by a model fitted on the other half of them; later seasons by the model fitted on all of them."""
from common import *
import lightgbm as lgb, joblib
from sklearn.linear_model import LogisticRegression
CAT = ["shot_type", "pe", "cpos", "spos", "man"]
NUM = ["dist", "angle", "ny", "rebound", "flurry_pos", "puck_travel_ft", "rush_v2", "time_into_shift_s", "gap", "prev_own", "prev_cand", "prev_shooter", "c_ud", "c_uy", "c_spg", "s_ud", "s_uy", "s_spg", "side_gap"]
HP = {"ev": dict(n_estimators=300, num_leaves=15, min_child_samples=200), "pp": dict(n_estimators=150, num_leaves=7, min_child_samples=100)}
(H / "models").mkdir(exist_ok=True); rep = {}
for st in ("ev", "pp"):
    t = pd.read_parquet(H / f"data/cand_{st}.parquet"); cats = {c: sorted(t[c].dropna().unique()) for c in CAT}; X = t[NUM + CAT].copy()
    for c in CAT: X[c] = pd.Categorical(X[c], categories=cats[c])
    fit = lambda m: lgb.LGBMClassifier(**HP[st], learning_rate=.05, reg_lambda=1., random_state=9, verbose=-1).fit(X[m], t.y[m])
    goal, hist = (t.target == 1).to_numpy(), (t.season <= 2023).to_numpy(); odd = (t.season % 2 == 1).to_numpy(); full = fit(goal & hist); a = {o: fit(goal & hist & (odd == o)) for o in (True, False)}
    p = np.empty(len(t)); p[~hist] = full.predict_proba(X[~hist])[:, 1]
    for o in (True, False): k = hist & (odd == o); p[k] = a[not o].predict_proba(X[k])[:, 1]
    def L(q): q = np.clip(q, 1e-5, 1 - 1e-5); return np.column_stack([np.log(q / (1 - q)), *[(t.cpos == k).to_numpy(float) for k in "CLRD"]])
    lo = L(p); fitted = goal & (t.season == 2024).to_numpy(); cal = LogisticRegression(C=1e4, fit_intercept=False, max_iter=1000).fit(lo[fitted], t.y[fitted]); p = cal.predict_proba(lo)[:, 1]   # §35 repair 3
    t["p"] = p; share = t[goal & hist].groupby("cpos").y.mean(); t["flat"] = t.cpos.map(share)
    t[["season", "game_id", "sid", "event_idx", "target", "xg", "shooter", "cand", "y", "cpos", "p", "flat"]].to_parquet(H / f"data/pass_{st}.parquet", index=False)
    g = full.booster_.feature_importance("gain"); rep[st] = {"recalibration": dict(zip(["slope", *"CLRD"], cal.coef_[0].round(3).tolist())), "training_goals": int(t[goal & hist].sid.nunique()), "gain": dict(sorted(zip(NUM + CAT, (g / g.sum()).round(3).tolist()), key=lambda q: -q[1])), "flat": share.round(4).to_dict()}
    joblib.dump({"model": full, "cal": cal, "num": NUM, "cat": CAT, "cats": cats}, H / f"models/passer_{st}.joblib")
print(json.dumps(rep, indent=1)); json.dump(rep, open(H / "out/passer_model.json", "w"), indent=1)
