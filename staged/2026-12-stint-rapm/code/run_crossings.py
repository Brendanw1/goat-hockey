"""Part B: gates E1-E3 for inferred blue-line crossings. out/crossing_gates.json"""
import glob
import json
import sys

import numpy as np
import pandas as pd

import rapm as R
from build_stints import T, zone_track

REPO, OUT = R.DATA.parent.parent.parent, R.DATA.parent / "out"
sys.path.insert(0, str(REPO / "pipeline"))
from rawio import lines  # noqa: E402

res = {}
# ---------------------------------------------------------------- E2: hand tags
# NHL feed events per game, 2025-26 regulation: takeaways 9, giveaways 31, hits 41.
# Shots, goals, faceoffs and penalties are kept in full. Hits are not tagged in
# this data, so 41 puck recoveries stand in for them (a stand-in, not a match).
d = pd.concat([pd.read_csv(f).assign(g=i) for i, f in enumerate(sorted(glob.glob(str(R.DATA / "bdc/*Events.csv"))))])
d = d[d.Period <= 3].reset_index(drop=True)
ck = d.Clock.str.split(":", expand=True).astype(int)
d["s"] = (1200 - ck[0] * 60 - ck[1]).clip(0, 1200)
d["home"] = d.Team == d.Home_Team
full = d.Event.isin(["Shot", "Goal", "Faceoff Win", "Penalty Taken"])
rng = np.random.default_rng(24)
P = {("Takeaway",): 9, ("Incomplete Play",): 31, ("Puck Recovery",): 41}


def direction(x):
    v = np.sign(x.X_Coordinate) * np.where(x.home, 1, -1) * np.where(x.Period % 2 == 1, 1, -1)
    return 1 if v[x.Event.isin(["Shot", "Goal"]) & (x.X_Coordinate.abs() > 25)].sum() >= 0 else -1


D0 = {g: direction(x) for g, x in d.groupby("g")}
en = d[d.Event == "Zone Entry"]
truth = en.groupby(["g", "home"]).size()
carried = en[en.Detail_1 == "Carried"].groupby(["g", "home"]).size()
chk = np.sign(en.X_Coordinate) * np.where(en.home, 1, -1) * np.where(en.Period % 2 == 1, 1, -1) * en.g.map(D0)
res["E2_direction_ok"] = float((chk > 0).mean())
rs, rc, tot, hit = [], [], [], []
rate = {k[0]: n * 10 / (d.Event == k[0]).sum() for k, n in P.items()}
for _ in range(200):
    m = full | (rng.random(len(d)) < d.Event.map(rate).fillna(0))
    inf, h = {}, 0
    for g, x in d[m & d.X_Coordinate.notna()].groupby("g"):
        flip = np.where(x.Period % 2 == 1, 1, -1) * D0[g]
        z = np.where(x.X_Coordinate.abs() <= 25, 0, np.sign(x.X_Coordinate) * flip).astype(int)
        sec = ((x.Period - 1) * 1200 + x.s).to_numpy()
        _, c = zone_track(sec, z, (x.Event == "Faceoff Win").to_numpy(), x.Period.to_numpy())
        for hm, a, b in ((True, 0, 1), (False, 0, -1)):
            t = np.array([q[0] for q in c if q[1] == a and q[2] == b])
            inf[(g, hm)] = len(t)
            tr = en[(en.g == g) & (en.home == hm)]
            ts = ((tr.Period - 1) * 1200 + tr.s).to_numpy()
            h += sum(np.abs(ts - q).min() <= 10 for q in t)
    s = pd.Series(inf).reindex(truth.index)
    rs.append(R.r(s, truth)); rc.append(R.r(s, carried)); tot.append(s.sum() / truth.sum()); hit.append(h / s.sum())
res["E2"] = {"r_all": np.mean(rs), "r_all_p5_p95": list(np.percentile(rs, [5, 95])), "r_carried": np.mean(rc), "inferred_over_tagged": np.mean(tot),
             "inferred_within_10s_of_a_tag": np.mean(hit), "n_team_games": len(truth), "tagged": int(truth.sum())}
print(res, flush=True)
# ---------------------------------------------------------------- E1: EDGE zone time
S = R.load([2024]); t = R.minutes(S)
oz = R.minutes(S, {"h": S.s_zo.to_numpy(float), "a": S.s_zd.to_numpy(float)})
nz = R.minutes(S, "s_zn")
known = R.minutes(S, {c: (S.s_zo + S.s_zn + S.s_zd).to_numpy(float) for c in "ha"})
e = {}
for l in lines(REPO / "hockey_mart/data/raw_nhl/edge_skater_detail.pages.jsonl"):
    q = json.loads(l); z = q.get("zoneTimeDetails") or {}
    if z.get("offensiveZoneEvPctg") is not None:
        e[q["nhl_pid"]] = (z["offensiveZoneEvPctg"], z["neutralZonePctg"])
e = pd.DataFrame(e, index=["oz", "nz"]).T
j = pd.concat([e, (oz / known).rename("my"), (nz / known).rename("mynz"), t.rename("t")], axis=1).dropna()
j = j[j.t >= 24000]
res["E1"] = {"r": R.r(j.oz, j.my), "n": len(j), "mean_edge": j.oz.mean(), "mean_mine": j.my.mean(), "nz_edge": j.nz.mean(), "nz_mine": j.mynz.mean()}
print(res["E1"], flush=True)
# ---------------------------------------------------------------- E3: repeatability
G3 = [.3, 1., 3., 10., 30., 100., 300., 1000.]
POS = R.positions()
FROM = {"exit": {"h": "s_zd", "a": "s_zo"}, "entry": {"h": "s_zn", "a": "s_zn"}}
if __name__ == "__main__":
    for w, seas in R.WIN.items():
        S = R.load(seas); sk, gl = R.index(S); ns, ng = len(sk), len(gl)
        m2 = pd.concat([R.minutes(S[S.game % 2 == q]) for q in (0, 1)], axis=1).fillna(0).min(axis=1) / 60
        ok = m2.index[m2 >= 400]; pos = POS.pos.reindex(ok)
        for kind in ("exit", "entry"):
            ex = lambda c: S[FROM[kind][c]].to_numpy(float)
            X, h, y = R.rows(S, sk, gl, seas, exposure=ex, count=lambda c: S[f"{kind}_{c}"].to_numpy(float), goalies=False)
            keep = [ex(c) > 0 for c in "ha"]
            G, b = R.normal(X, h, y, R.labels(S, "fold", keep), 5)
            ls, *_ = R.cv(G, b, ns, ng, G3, goalies=False); del G
            G, b = R.normal(X, h, y, R.labels(S, "half", keep), 2)
            A, B = (R.solve(g, q, ns, ng, ls, ls) for g, q in zip(G, b)); del G, X
            o = {"lam": ls, "rate_per_zone_hour": float(sum(q.sum() for q in y) / sum(q.sum() for q in h))}
            for side, a0 in (("off", 0), ("def", ns)):
                u, v = pd.Series(A[a0:a0 + ns], sk), pd.Series(B[a0:a0 + ns], sk)
                o[side] = R.r(u[ok], v[ok])
                for nm, pp in (("D", pos == "D"), ("F", pos != "D")):
                    o[f"{side}_{nm}"] = R.r(u[ok[pp]], v[ok[pp]])
            res[f"E3_{w}_{kind}"] = o
            print(w, kind, o, flush=True)
    (OUT / "crossing_gates.json").write_text(json.dumps(res, indent=1, default=float))
