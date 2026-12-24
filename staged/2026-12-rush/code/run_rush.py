"""§27: build the rush input for 16 seasons, then R1 and R2."""
import glob, json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; REPO = H.parents[2]; FIX = REPO/"staged/2026-12-season-fix"
sys.path[:0] = [str(H), str(FIX/"code")]
import hockey_features as F
from rush import rush_features, is_rush, BLUE
F.EXT = REPO/"hockey_mart/data/external/fastRhockey-nhl-v2"
W = [4, 5, 6, 7, 8, 10, 12, 15]; OUT = H.parent/"data/rush.parquet"; R = {}
if not OUT.exists():
    p = []
    for y in range(2010, 2026):
        e = F.load_season(y, ["event", "event_idx", "period", "game_seconds", "game_id", "event_team_abbr", "x", "y"])
        e = e.sort_values(["game_id", "period", "game_seconds", "event_idx"]).reset_index(drop=True)
        p.append(rush_features(e)); print(y, len(p[-1]), flush=True)
    pd.concat(p).drop_duplicates(["game_id", "event_idx"]).to_parquet(OUT, index=False)
b = pd.read_parquet(FIX/"data/xg_features_v65.parquet").drop_duplicates(["game_id", "event_idx"])
f = pd.read_parquet(OUT); f["game_id"] = f.game_id.astype("int64")
m = b.merge(f, on=["game_id", "event_idx"], how="left"); R["matched"] = float(m.how.notna().mean())
m["how"] = m.how.fillna("none"); m["origin"] = m.origin.fillna("none")
five = m[(m.home_skaters == 5) & (m.away_skaters == 5) & (m.empty_net == 0) & m.event.isin(["Shot", "Goal"])]
g = five[(five.season == 2021) & (five.event == "Goal")]; T = {}
for w in W:
    r = is_rush(g, w) == 1; q = g[r]; a = is_rush(five[five.season == 2021], w) == 1; s21 = five[five.season == 2021]
    T[w] = {"goal_share": r.mean(), "d_origin": (q.origin == "D").mean(), "n_turnover": (q[q.origin == "N"].how == "turnover").mean(), "d_turnover": (q[q.origin == "D"].how == "turnover").mean(), "d_opp_attempt": (q[q.origin == "D"].how == "opp_attempt").mean(),
            "shot_share": a.mean(), "goal_rate_rush": s21[a].target.mean(), "goal_rate_other": s21[~a].target.mean()}
t = pd.DataFrame(T).T; print(t.round(3).to_string()); w = int((t.goal_share - .478).abs().idxmin())
R.update(W=w, R1_table=T, R1=bool(abs(t.d_origin[w]-.65) <= .1 and abs(t.n_turnover[w]-.51) <= .1))
print("W", w, "R1", R["R1"])
print("by season at W:\n", five.assign(r=is_rush(five, w)).groupby("season").apply(lambda q: pd.Series({"shots": q.r.mean(), "goals": q[q.event == "Goal"].r.mean(), "rate_rush": q[q.r == 1].target.mean(), "rate_other": q[q.r == 0].target.mean()})).round(3).to_string())

# R2: hand tags, thinned as in §26
sys.argv = ["x"]; src = (FIX/"code/entry_errors.py").read_text().split("rng=np.random.default_rng(24)")[0].replace("H=Path(__file__).resolve().parent", "H=FIX/'code'"); exec(src); H = Path(__file__).resolve().parent
d = d.sort_values(["g", "Period", "t"], kind="stable").reset_index(drop=True); rng = np.random.default_rng(27)
shot = d.Event.isin(["Shot", "Goal"]).to_numpy(); ent = d.Event.eq("Zone Entry").to_numpy(); fo = d.Event.eq("Faceoff Win").to_numpy()
key = (d.g*10+d.Period).to_numpy(); tt = d.t.to_numpy(float); hm = d.home.to_numpy(); z = d.z.to_numpy()*np.where(hm, 1, -1); zr = d.z.to_numpy()
def back(i, keep, ok, lim=60):
    j = i-1
    while j >= 0 and key[j] == key[i] and tt[i]-tt[j] <= lim:
        if keep[j]:
            v = ok(j)
            if v is not None: return v
        j -= 1
    return np.nan
S = [i for i in np.flatnonzero(shot) if z[i] == 1]; al = np.ones(len(d), bool)
since = np.array([back(i, al, lambda j: tt[i]-tt[j] if ent[j] and hm[j] == hm[i] else None) for i in S])
stats = {(w_, c): [] for w_ in W for c in (4, 6, 8)}
for _ in range(50):
    keep = (full | (rng.random(len(d)) < d.Event.map(rate).fillna(0))).to_numpy() & d.X_Coordinate.notna().to_numpy()
    def gapf(i):
        b_ = 1 if hm[i] else -1
        return back(i, keep, lambda j: (np.nan if fo[j] else tt[i]-tt[j]) if zr[j]*b_ <= 0 else (np.nan if fo[j] else None))
    gp = np.array([gapf(i) for i in S])
    for (w_, c), L in stats.items():
        pr, tr_ = gp <= w_, since <= c; L.append(((pr & tr_).sum()/max(pr.sum(), 1), (pr & tr_).sum()/tr_.sum(), pr.mean(), tr_.mean()))
Q = {f"W{w_}_true{c}": dict(zip(("precision", "recall", "flagged", "true_share"), np.mean(L, 0))) for (w_, c), L in stats.items()}
print("attempts tagged", len(S)); print(pd.DataFrame(Q).T.round(3).to_string())
k = Q[f"W{w}_true6"]; R.update(R2_table=Q, R2=bool(k["precision"] >= .6 and k["recall"] >= .6)); print("R2", R["R2"], k)
json.dump(R, open(H.parent/"out/r1_r2.json", "w"), indent=1, default=float)
