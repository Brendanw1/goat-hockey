"""Part A gates S0-S4 on the four unseen windows. Writes out/rapm_gates.json."""
import json
import sys
import time

import numpy as np
import pandas as pd

import rapm as R

REPO = R.DATA.parent.parent.parent
OUT = R.DATA.parent / "out"
sys.path.insert(0, str(REPO / "pipeline"))
from build_rapm_v7 import design, ridge_solve  # noqa: E402  production code, imported

POS = R.positions()
MART = R.DATA / "xg_features_v65.parquet"   # rebuilt mart, with xg_v1 refitted to the frozen spec
res = {}


def raw_net(S):
    """On-ice net xG per 60 and minutes, per skater."""
    t = R.minutes(S)
    f = R.minutes(S, {"h": S.xg_h.to_numpy(float), "a": S.xg_a.to_numpy(float)})
    a = R.minutes(S, {"h": S.xg_a.to_numpy(float), "a": S.xg_h.to_numpy(float)})
    return pd.DataFrame({"min": t / 60, "net": (f - a) / t * 3600, "xga": a / t * 3600})


def main_team(S):
    parts = [pd.DataFrame({"p": S[f"{c}{j}"], "t": S[side].astype(str), "d": S.dur})
             for c, side in (("h", "home"), ("a", "away")) for j in range(5)]
    d = pd.concat(parts).groupby(["p", "t"]).d.sum().reset_index().sort_values("d")
    return d.drop_duplicates("p", keep="last").set_index("p").t


def production(seasons):
    ev = pd.read_parquet(MART)
    ev = ev[ev.event.isin(("Shot", "Goal")) & (ev.game_id // 1_000_000).isin(seasons) & (ev.game_id // 10_000 % 100 == 2)]
    ev = ev.drop_duplicates(["game_id", "event_idx"]).reset_index(drop=True)
    ev["season"] = (ev.game_id // 1_000_000).astype(int)     # undo the shifted labels
    even, y, out = (ev.game_id % 2 == 0).to_numpy(), ev.xg_v1.to_numpy(), {}
    for kind, d in (("off", False), ("def", True)):
        X, meta, nt, nf = design(ev, defend=d, pooled=True)
        out[kind] = [pd.Series(ridge_solve((X[m].T @ X[m]).toarray(), X[m].T @ y[m], 1000., nf)[:nt], meta["pids"])
                     for m in (even, ~even)]
    return out


def split(b, sk, ns):
    return pd.Series(b[:ns], sk), pd.Series(b[ns:2 * ns], sk)


for w, seasons in R.WIN.items():
    t0 = time.time()
    S = R.load(seasons)
    sk, gl = R.index(S)
    ns, ng = len(sk), len(gl)
    hrs = R.minutes(S) / 60
    game = [np.ones(len(S), bool)] * 2
    out = {"stints": len(S), "skaters": ns, "goalies": ng}
    even, odd = S[S.game % 2 == 0], S[S.game % 2 == 1]
    m2 = pd.concat([R.minutes(even), R.minutes(odd)], axis=1).fillna(0).min(axis=1) / 60
    ok = m2.index[m2 >= 400]
    D = [p for p in ok if POS.pos.get(p) == "D"]
    F = [p for p in ok if POS.pos.get(p) in ("C", "L", "R")]
    fits = {}
    for resp, cnt in (("X", lambda c: S[f"xg_{c}"].to_numpy(float)),
                      ("S", lambda c: S[f"g_{c}"].to_numpy(float) - S[f"xg_{c}"].to_numpy(float))):
        X, h, y = R.rows(S, sk, gl, seasons, count=cnt)
        G, b = R.normal(X, h, y, R.labels(S, "fold", game), 5)
        ls, lg, e1, seen = R.cv(G, b, ns, ng)
        # without goalies: same rows, goalie columns removed
        keep = np.r_[0:2 * ns, 2 * ns + ng:G[0].shape[0]]
        G0, b0 = [g[np.ix_(keep, keep)] for g in G], [q[keep] for q in b]
        ls0, _, e0, _ = R.cv(G0, b0, ns, 0, goalies=False)
        beta = R.solve(sum(G), sum(b), ns, ng, ls, lg)
        null = np.r_[2 * ns + ng:G[0].shape[0]]
        en = sum(R.held_out(g[np.ix_(null, null)], q[null],
                            np.linalg.lstsq((sum(G) - g)[np.ix_(null, null)], (sum(b) - q)[null], rcond=None)[0])
                 for g, q in zip(G, b))
        del G, G0
        Gh, bh = R.normal(X, h, y, R.labels(S, "half", game), 2)
        half = [R.solve(g, q, ns, ng, ls, lg) for g, q in zip(Gh, bh)]
        (o1, d1), (o2, d2) = split(half[0], sk, ns), split(half[1], sk, ns)
        gm = [pd.Series(np.bincount(np.searchsorted(gl, np.r_[q.hg, q.ag]), np.r_[q.dur, q.dur], ng), gl) / 60 for q in (even, odd)]
        gk = gl[(gm[0].to_numpy() >= 1000) & (gm[1].to_numpy() >= 1000)]
        g1, g2 = (pd.Series(q[2 * ns:2 * ns + ng], gl) for q in half)
        out[resp] = {"lam_skater": ls, "lam_goalie": lg, "lam_skater_nogoalie": ls0,
                     "gain_vs_null_with_goalie": en - e1, "gain_vs_null_without": en - e0,
                     "off_all": R.r(o1[ok], o2[ok]), "def_all": R.r(d1[ok], d2[ok]),
                     "off_D": R.r(o1[D], o2[D]), "def_D": R.r(d1[D], d2[D]),
                     "off_F": R.r(o1[F], o2[F]), "def_F": R.r(d1[F], d2[F]),
                     "n_D": len(D), "n_F": len(F), "goalie_split": R.r(g1[gk], g2[gk]), "n_goalies": len(gk),
                     "sd_off": float(np.std(beta[:ns][np.isin(sk, ok)])), "sd_def": float(np.std(beta[ns:2 * ns][np.isin(sk, ok)])),
                     "sd_goalie": float(np.std(beta[2 * ns:2 * ns + ng][np.isin(gl, gk)])),
                     "fixed": [round(float(v), 3) for v in beta[2 * ns + ng:]]}
        fits[resp] = beta
        if resp == "X" and w == "U4":            # S0: known answer on the real design
            rng = np.random.default_rng(1)
            tb = np.r_[rng.normal(0, .15, 2 * ns), rng.normal(0, .15, ng), beta[2 * ns + ng:]]
            for tag, sc in (("low_noise", .05), ("real_noise", np.sqrt(.35))):
                yy = [hh * (xx @ tb) + rng.normal(0, sc, len(hh)) * np.sqrt(hh) for xx, hh in zip(X, h)]
                bb = sum(xx.T @ v for xx, v in zip(X, yy))
                rec = R.solve(sum(Gh), bb, ns, ng, .1 if tag == "low_noise" else ls, .1 if tag == "low_noise" else lg)
                i = np.isin(sk, ok)
                out[f"sim_{tag}"] = [R.r(rec[:ns][i], tb[:ns][i]), R.r(rec[ns:2 * ns][i], tb[ns:2 * ns][i]),
                                     R.r(rec[2 * ns:2 * ns + ng][np.isin(gl, gk)], tb[2 * ns:2 * ns + ng][np.isin(gl, gk)])]
        del Gh, X
    # ---- production design on the same games
    P = production(seasons)
    cD = [p for p in D if all(p in s.index for s in P["def"])]
    cA = [p for p in ok if all(p in s.index for s in P["off"])]
    out["production"] = {"def_D": R.r(P["def"][0][cD], P["def"][1][cD]), "off_all": R.r(P["off"][0][cA], P["off"][1][cA]), "n_D": len(cD)}
    # ---- S3: players who changed teams
    last, nx = S[S.season == seasons[-1]], R.load([R.NEXT[w]])
    t1, t2, a, z = main_team(last), main_team(nx), raw_net(S), raw_net(nx)
    ids = [p for p in t1.index.intersection(t2.index) if t1[p] != t2[p] and a["min"][p] >= 800 and z["min"][p] >= 400]
    # ARI -> UTA and similar relocations are the same club
    ids = [p for p in ids if {t1[p], t2[p]} not in ({"ARI", "UTA"}, {"PHX", "ARI"}, {"ATL", "WPG"})]
    o, d = split(fits["X"], sk, ns)
    out["movers"] = {"n": len(ids), "rapm_net": R.r((o - d)[ids], z.net[ids]), "raw_net": R.r(a.net[ids], z.net[ids]),
                     "rapm_def_xga": R.r(d[ids], z.xga[ids]), "raw_xga": R.r(a.xga[ids], z.xga[ids])}
    res[w] = out
    print(w, round(time.time() - t0), "s", json.dumps(out, default=float), flush=True)
    (OUT / "rapm_gates.json").write_text(json.dumps(res, indent=1, default=float))

# ---- S0 minutes
S = R.load([2025]); t = (R.minutes(S) / 60).rename("min")
mp = pd.read_csv(REPO / "hockey_mart/data/external/moneypuck/2025_regular_skaters.csv")
mp = mp[mp.situation == "5on5"].set_index("playerId")
j = pd.concat([t, mp.icetime / 60], axis=1).dropna()
res["minutes_vs_moneypuck"] = {"r": R.r(j["min"], j.icetime), "n": len(j), "mp_season": sorted(map(int, mp.season.unique())), "ratio": float(j["min"].sum() / j.icetime.sum())}
print(res["minutes_vs_moneypuck"])
(OUT / "rapm_gates.json").write_text(json.dumps(res, indent=1, default=float))
