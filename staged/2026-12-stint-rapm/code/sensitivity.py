"""Not a gate. Do ratings depend on the faceoff columns? A goal ends its stint,
so 'share of stint after a faceoff' is partly caused by the goal itself. Also a
bootstrap over players for the traded-player comparison (S3)."""
import json, numpy as np, pandas as pd, rapm as R
from pathlib import Path
out = {}
seas = R.WIN["U3"]; S = R.load(seas); sk, gl = R.index(S); ns, ng = len(sk), len(gl)
m = R.minutes(S).reindex(sk).to_numpy() / 60; ok = m >= 1000
for resp, cnt, ls, lg in (("X", lambda c: S[f"xg_{c}"].to_numpy(float), 10, 100), ("S", lambda c: S[f"g_{c}"].to_numpy(float) - S[f"xg_{c}"].to_numpy(float), 300, 300)):
    X, h, y = R.rows(S, sk, gl, seas, count=cnt)
    G, b = R.normal(X, h, y, [np.zeros(len(q), int) for q in h], 1); G, b = G[0], b[0]
    f0 = 2 * ns + ng; keep = np.r_[0:f0 + 8, f0 + 11:len(b)]
    a, c = R.solve(G, b, ns, ng, ls, lg), R.solve(G[np.ix_(keep, keep)], b[keep], ns, ng, ls, lg)
    out[resp] = {"off": R.r(a[:ns][ok], c[:ns][ok]), "def": R.r(a[ns:2*ns][ok], c[ns:2*ns][ok]), "goalie": R.r(a[2*ns:f0], c[2*ns:f0])}
print(json.dumps(out, indent=1)); (R.DATA.parent / "out/sensitivity.json").write_text(json.dumps(out, indent=1))
del G, X, S
# ---- S3 bootstrap over players
import re
src = Path(__file__).with_name("run_rapm.py").read_text()
ns_ = {"R": R, "np": np, "pd": pd}
for f in ("raw_net", "main_team"):
    exec(re.search(rf"def {f}\(.*?(?=\n\n\n)", src, re.S).group(0), ns_)
rng, D = np.random.default_rng(5), []
for w, seas in R.WIN.items():
    S = R.load(seas); sk, gl = R.index(S); ns, ng = len(sk), len(gl)
    g = json.loads((R.DATA.parent / "out/rapm_gates.json").read_text())[w]["X"]
    X, h, y = R.rows(S, sk, gl, seas, count=lambda c: S[f"xg_{c}"].to_numpy(float))
    G, b = R.normal(X, h, y, [np.zeros(len(q), int) for q in h], 1)
    be = R.solve(G[0], b[0], ns, ng, g["lam_skater"], g["lam_goalie"]); del G, X
    net = pd.Series(be[:ns] - be[ns:2 * ns], sk)
    nx = R.load([R.NEXT[w]]); t1, t2 = ns_["main_team"](S[S.season == seas[-1]]), ns_["main_team"](nx)
    a, z = ns_["raw_net"](S), ns_["raw_net"](nx)
    ids = [p for p in t1.index.intersection(t2.index) if t1[p] != t2[p] and a["min"][p] >= 800 and z["min"][p] >= 400
           and {t1[p], t2[p]} not in ({"ARI", "UTA"}, {"PHX", "ARI"}, {"ATL", "WPG"})]
    D.append((net[ids].to_numpy(), a.net[ids].to_numpy(), z.net[ids].to_numpy()))
bs = [np.mean([R.r(n[i], z[i]) - R.r(a[i], z[i]) for n, a, z in D for i in [rng.integers(0, len(n), len(n))]]) for _ in range(4000)]
out["S3"] = {"mean_diff": float(np.mean([R.r(n, z) - R.r(a, z) for n, a, z in D])), "ci95": list(np.percentile(bs, [2.5, 97.5])), "p_le_0": float(np.mean(np.array(bs) <= 0)), "n": [len(q[0]) for q in D]}
# ---- crossing ratings, both sides, 2023-24 to 2025-26 (experimental: E2 failed)
seas = (2023, 2024, 2025); S = R.load(seas); sk, gl = R.index(S); ns, ng = len(sk), len(gl)
FROM = {"exit": {"h": "s_zd", "a": "s_zo"}, "entry": {"h": "s_zn", "a": "s_zn"}}
T = R.positions()[["name", "pos"]].join((R.minutes(S) / 60).round(0).rename("min_5v5"), how="right")
for k in ("exit", "entry"):
    X, h, y = R.rows(S, sk, gl, seas, exposure=lambda c: S[FROM[k][c]].to_numpy(float), count=lambda c: S[f"{k}_{c}"].to_numpy(float), goalies=False)
    G, b = R.normal(X, h, y, [np.zeros(len(q), int) for q in h], 1); be = R.solve(G[0], b[0], ns, ng, 10., 10.); del G, X
    for side, a0 in (("for", 0), ("against", ns)):
        v = pd.Series(be[a0:a0 + ns], sk); T[f"{k}_{side}"] = (v - np.average(v, weights=T.min_5v5.reindex(sk))).round(2)
T[T.min_5v5 >= 800].sort_values("entry_against").to_csv(R.DATA.parent / "out/crossing_ratings_2023_25_EXPERIMENTAL.csv", index_label="nhl_pid")
q = T[T.min_5v5 >= 1500]
for c, asc in (("entry_for", False), ("exit_for", False), ("entry_against", True), ("exit_against", True)): print(c, q.sort_values(c, ascending=asc)[["name", "pos", c]].head(8).values.tolist())
print(json.dumps(out, indent=1)); (R.DATA.parent / "out/sensitivity.json").write_text(json.dumps(out, indent=1))
# ---- candidate vs live file
L = json.loads(Path("/Users/brendanwaterval/Projects/goat-hockey/hockey_mart/data/export/web/rapm.json").read_text()); N = json.loads((R.DATA.parent / "out/rapm.json").read_text())
print("same keys", list(L) == list(N), list(L["players"][0]) == list(N["players"][0]), len(L["players"]), len(N["players"]))
l, n = (pd.DataFrame(d["players"]).set_index("nhl_pid") for d in (L, N)); j = l.join(n, lsuffix="_live", rsuffix="_new", how="inner")
print(len(j), {c: round(j[f"{c}_live"].corr(j[f"{c}_new"]), 3) for c in ("off82", "def82")}, "null pid", n.pid.isna().sum(), l.pid.isna().sum(), "null pos", n.pos.isna().sum(), l.pos.isna().sum(), "bad", n.isna().sum().to_dict())
for nm, d in (("live", l), ("new", n)):
    print(nm, "off", d.sort_values("off82", ascending=False).head(10)[["name", "off82"]].values.tolist()); print(nm, "def D", d[d.pos == "D"].sort_values("def82").head(10)[["name", "def82"]].values.tolist())
