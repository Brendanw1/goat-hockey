"""Career fit 2010-2025 (2013-14 missing). Gate S5 and the candidate rapm.json.
Penalties are the medians chosen by CV in the four gate windows."""
import json
import sys

import numpy as np
import pandas as pd

import rapm as R

REPO, OUT = R.DATA.parent.parent.parent, R.DATA.parent / "out"
sys.path.insert(0, str(REPO / "pipeline"))
from build_id_map import load_map  # noqa: E402
from build_rapm_v7 import ELITE  # noqa: E402

GATES = json.loads((OUT / "rapm_gates.json").read_text())
CROSS = json.loads((OUT / "crossing_gates.json").read_text())
SEAS = [s for s in range(2010, 2026) if s != 2013]
med = lambda k, resp: float(np.exp(np.median([np.log(GATES[w][resp][k]) for w in R.WIN])))
POS = R.positions()
ids = [R.index(pd.read_parquet(R.DATA / f"stints_{s}.parquet", columns=[f"{c}{j}" for c in "ha" for j in range(5)] + ["hg", "ag"])) for s in SEAS]
sk, gl = (np.unique(np.concatenate([i[k] for i in ids])) for k in (0, 1))
ns, ng = len(sk), len(gl)
print("skaters", ns, "goalies", ng, flush=True)

mins = pd.Series(0., sk); games = pd.Series(0, sk); gmin = pd.Series(0., gl)
G = [0, 0]; b = {"X": [0, 0], "S": [0, 0]}; early = 0; early_b = 0
for s in SEAS:
    S = R.load([s])
    mins = mins.add(R.minutes(S) / 60, fill_value=0)
    pl = pd.concat([S[["game", f"{c}{j}"]].set_axis(["g", "p"], axis=1) for c in "ha" for j in range(5)]).drop_duplicates()
    games = games.add(pl.p.value_counts(), fill_value=0)
    gmin = gmin.add(pd.Series(np.r_[S.dur, S.dur]).groupby(np.r_[S.hg, S.ag]).sum() / 60, fill_value=0)
    X, h, y = R.rows(S, sk, gl, SEAS, count=lambda c: S[f"xg_{c}"].to_numpy(float))
    ys = [S[f"g_{c}"].to_numpy(float) - S[f"xg_{c}"].to_numpy(float) for c in "ha"]
    if s == 2025:
        early, early_b = G[0] + G[1], b["X"][0] + b["X"][1]
        last = (X, h, y, S)
    lab = R.labels(S, "half", [np.ones(len(S), bool)] * 2)
    g, bb = R.normal(X, h, y, lab, 2)
    for q in (0, 1):
        G[q] = G[q] + g[q]; b["X"][q] = b["X"][q] + bb[q]
        b["S"][q] = b["S"][q] + sum(xx.T @ (yy * (l == q)) for xx, yy, l in zip(X, ys, lab))
    del g
    print(s, end=" ", flush=True)
lx, gx, lsv, gsv = med("lam_skater", "X"), med("lam_goalie", "X"), med("lam_skater", "S"), med("lam_goalie", "S")
beta = R.solve(G[0] + G[1], b["X"][0] + b["X"][1], ns, ng, lx, gx)
half = [R.solve(G[q], b["X"][q], ns, ng, lx, gx) for q in (0, 1)]
save = R.solve(G[0] + G[1], b["S"][0] + b["S"][1], ns, ng, lsv, gsv)
del G
# ---- 2025-26 from a fit that stops at 2024-25: same check as production's year-to-year
e = R.solve(early, early_b, ns, ng, lx, gx); del early
X, h, y, S = last
num, den = [pd.Series(0., sk) for _ in range(2)], pd.Series(0., sk)
for xx, hh, yy in zip(X, h, y):
    A = xx[:, :ns].tocsc()
    num[0] += A.T @ (hh * (xx @ e)); num[1] += A.T @ yy; den += A.T @ hh
i = den.index[(den >= 400 / 60) & (mins.reindex(den.index) - den * 60 >= 400)]
yoy = R.r((num[0] / den)[i], (num[1] / den)[i])
# ---- tables
o, d = pd.Series(beta[:ns], sk), pd.Series(beta[ns:2 * ns], sk)
ok = mins.index[mins >= 1000]
st = {k: R.r(half[0][a:a + ns][np.isin(sk, ok)], half[1][a:a + ns][np.isin(sk, ok)]) for k, a in (("off", 0), ("def", ns))}
T = pd.DataFrame({"off60": o, "def60": d, "min": mins, "games": games}).join(POS)
w = T["min"]; T["off60"] -= np.average(T.off60, weights=w); T["def60"] -= np.average(T.def60, weights=w)
T["off82"], T["def82"] = (T[c] * T["min"] / T.games / 60 * 82 for c in ("off60", "def60"))
F = T[(T.games >= 100) & T.pos.isin(["C", "L", "R"])].sort_values("off60", ascending=False)
full = pd.read_parquet(REPO / "hockey_mart/data/mart/xg_features_v65.parquet", columns=["event_player_1_id", "event_player_1_name"]).dropna().drop_duplicates("event_player_1_id").set_index("event_player_1_id").event_player_1_name
T["name"] = [full.get(p, n) for p, n in zip(T.index, T.name)]; F = F.assign(name=T.name.reindex(F.index))
top = list(F.name[:10]); mcd = int(np.where(F.name == "Connor McDavid")[0][0]) + 1; elite = len(ELITE & set(top))
s5 = {"mcdavid": mcd, "elite_top10": elite, "top10": top, "career_stability": st, "yoy": yoy, "yoy_n": len(i), "lam": [lx, gx, lsv, gsv]}
print("\n", s5)
for t, q in (("offense F", F), ("net D", T[(T.games >= 300) & (T.pos == "D")].assign(net=lambda q: q.off60 - q.def60).sort_values("net", ascending=False)),
             ("defense D", T[(T.games >= 300) & (T.pos == "D")].sort_values("def60"))):
    print(t); print(q.head(15).round(3).to_string())
ga = pd.DataFrame({"gax60_allowed": save[2 * ns:2 * ns + ng], "xg60_allowed": beta[2 * ns:2 * ns + ng], "min": gmin.reindex(gl).to_numpy()}, gl).join(POS.name)
ga = ga[ga["min"] >= 5000].sort_values("gax60_allowed"); print(ga.head(12).round(3).to_string()); print(ga.tail(4).round(3).to_string())
ga.to_csv(OUT / "goalie_terms.csv")
fin = pd.Series(save[:ns], sk); T["finish60"] = fin; print(T[T.games >= 200].sort_values("finish60", ascending=False).head(10)[["name", "finish60"]])
T.drop(columns=["gp"]).round(4).to_csv(OUT / "stint_rapm_career.csv", index_label="nhl_pid")
idmap = load_map()
P = T[T.games >= 100].sort_values("off82", ascending=False)   # no top-1000 cut: it drops defensive specialists
doc = {"season": "2010-2026 pooled, 5v5, without 2013-14", "design": "stint-level, both teams, goalie, score, home, faceoff zone",
       "label": "descriptive attribution, candidate §24",
       "stability": {"off_coef": round(st["off"], 3), "def_coef": round(st["def"], 3), "note": "split-half by game, skaters with 1000+ 5v5 minutes"},
       "gates": {"stability_off": round(st["off"], 3), "yoy": round(yoy, 3), "mcdavid_rank": mcd, "elite": f"{elite}/8"},
       "players": [{"nhl_pid": int(p), "pid": idmap.get(int(p)), "name": q.name_, "pos": q.pos if isinstance(q.pos, str) else None,
                    "gp_career": int(q.games), "off82": round(q.off82, 2), "def82": round(q.def82, 2), "events": int(q.min_)}
                   for p, q in zip(P.index, P.rename(columns={"name": "name_", "min": "min_"}).itertuples(index=False))]}
(OUT / "rapm.json").write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False))
(OUT / "career_gates.json").write_text(json.dumps(s5, indent=1))
