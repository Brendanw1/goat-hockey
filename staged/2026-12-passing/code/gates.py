"""All gates of §32, §33 (V2-V5) and §34 in one run. Settings are chosen on season pairs ending by 2023-24 and then used once."""
from rates import *
from sklearn.linear_model import LinearRegression
F = frames(); E, P = F["ev"], F["pp"]; R_ = {"team_goals_matched": [F["ev_teamgoals"], F["pp_teamgoals"]]}; HIST, TEST = range(2010, 2023), (2024, 2025); FE, FP = (500, 250), (100, 50)
for w in (E, P): w["g60"], w["a60"], w["x60"] = w.G / w["min"] * 60, w.A1 / w["min"] * 60, w.xG / w["min"] * 60; w["ga60"] = w.g60 + w.a60
E["onoff"] = ((E.G + E.TG) / E.eq_m - (E.teamG - E.G - E.TG) / (E.team_eq - E.eq_m)) * 60
# ---------- P1, P2
g = pd.read_parquet(H / "data/goals.parquet"); g = g[g.season >= 2025]; g = g[g[["home_skaters", "away_skaters"]].min(axis=1) >= 3]; b = box(["nhl_pid", "assists", "pp_goals", "goals", "is_goalie"]); b = b[(b.game_id // 10_000 % 100 == 2) & (b.season >= 2025)]; GO = set(b[b.is_goalie.astype(bool)].nhl_pid); b = b[~b.is_goalie.astype(bool)]   # §35: goalie assists are 0 in the box table
as_ = pd.concat([g[["season", c]].dropna().rename(columns={c: "pid"}) for c in ("event_player_2_id", "event_player_3_id")]).astype(int).query("pid not in @GO").groupby(["season", "pid"]).size(); bb = b.groupby(["season", "nhl_pid"])[["assists", "pp_goals"]].sum(); d = bb.assists.sub(as_.rename_axis(["season", "nhl_pid"]), fill_value=0); R_["P1"] = {"player_seasons": len(d), "equal": float((d == 0).mean()), "off": d[d != 0].astype(int).to_dict().__repr__()[:400], "assists": [int(as_.sum()), int(bb.assists.sum())]}
e = g[(g.home_skaters == g.away_skaters)].copy(); home = (e.event_team_abbr == e.home_abbr).to_numpy(); ids = np.where(home[:, None], e.reindex(columns=SIDES["home"]).to_numpy(float), e.reindex(columns=SIDES["away"]).to_numpy(float)); s_in = (ids == e.event_player_1_id.to_numpy(float)[:, None]).any(1); a_in = (ids == e.event_player_2_id.to_numpy(float)[:, None]).any(1) | e.event_player_2_id.isna().to_numpy()
R_["P2"] = {"goals": len(e), "both_on": float((s_in & a_in).mean()), "by_season": pd.Series(s_in & a_in).groupby(e.season.to_numpy()).mean().round(4).to_dict()}
# ---------- choose k and w
def choose(w, fn, ks, ws, floors):
    res = {}
    for wt in ws:
        for k in ks: w["_"] = fn(w, k, wt) / w["min"] * 60; res[(k, wt)] = r(pairs(w, HIST, floors, ["_"], ["a60"]), "_", "n_a60")
    best = {wt: max((v, k) for (k, q), v in res.items() if q == wt) for wt in ws}; top = max(best, key=lambda q: best[q][0]); wt = top if best[top][0] >= best[0][0] + .005 else 0; return best[wt][1], wt, {str(k): round(v, 4) for k, v in res.items()}
SET = {}
for nm, w, fl in (("ev", E, FE), ("pp", P, FP)):
    SET[nm + "32"] = choose(w, xa32, (25, 50, 100, 200, 400), (0, .25, .5, 1), fl); SET[nm + "34"] = choose(w, xa34, (2, 5, 10, 20, 40, 80), (0, .25, .5), fl)
    for v, fn in (("32", xa32), ("34", xa34)): k, wt, _ = SET[nm + v]; w["xA" + v] = fn(w, k, wt); w["xa" + v] = w["xA" + v] / w["min"] * 60; w["cr" + v] = w.x60 + w["xa" + v]
R_["settings"] = {k: {"k": v[0], "w": v[1], "grid": v[2]} for k, v in SET.items()}
# ---------- §32 P3-P5, §34 M2-M3
cols = ["x60", "a60", "xa32", "xa34", "cr32", "cr34", "g60", "ga60", "onoff"]; j = pairs(E, TEST, FE, cols, ["a60", "ga60", "onoff", "g60"]); R_["n_pairs"] = {"rows": len(j), "players": int(j.pid.nunique()), "by_pair": j.groupby("y").size().to_dict()}
def cmp(j, a, b, t): B = boot(j, [a, b], t); return {"r_new": round(r(j, a, t), 4), "r_old": round(r(j, b, t), 4), "gain": round(r(j, a, t) - r(j, b, t), 4), "ci": ci(B[:, 0] - B[:, 1]), "r_new_ci": ci(B[:, 0])}
P3 = cmp(j, "xa32", "a60", "n_a60"); P3["pass"] = P3["gain"] > 0 and P3["ci"][0] > -.02
M2 = cmp(j, "xa34", "xa32", "n_a60"); M2["pass"] = M2["gain"] > 0 and M2["ci"][0] > -.01; M2["against_raw"] = cmp(j, "xa34", "a60", "n_a60"); R_["P3"], R_["M2"] = P3, M2
for v in ("32", "34"):
    a, c = cmp(j, "cr" + v, "x60", "n_ga60"), cmp(j, "cr" + v, "x60", "n_onoff"); a["pass"], c["pass"], c["better"] = a["ci"][0] > 0, c["ci"][0] > -.02, c["ci"][0] > 0; R_["P4_" + v], R_["P5_" + v] = a, c
R_["by_pair"] = {int(y): {t: {c: round(r(q, c, t), 3) for c in cols} for t in ("n_a60", "n_ga60", "n_onoff", "n_g60")} for y, q in [*j.groupby("y")]}
# ---------- §34 M1, M4 passer chance
def passer(st, tol, ptol):
    t = pd.read_parquet(H / f"data/pass_{st}.parquet"); t = t[(t.target == 1) & (t.season >= 2025)]; L = lambda p: -(t.y * np.log(p) + (1 - t.y) * np.log(1 - p)); d = pd.DataFrame({"g": t.game_id, "d": L(t.p) - L(t.flat), "n": 1}).groupby("g").sum().to_numpy(); rng = np.random.default_rng(34); B = [(lambda q: q[:, 0].sum() / q[:, 1].sum())(d[rng.integers(0, len(d), len(d))]) for _ in range(2000)]
    from sklearn.metrics import roc_auc_score
    o = {"goals": int(t.sid.nunique()), "log_loss": float(L(t.p).mean()), "flat": float(L(t.flat).mean()), "diff_ci": ci(B), "auc": roc_auc_score(t.y, t.p), "auc_flat": roc_auc_score(t.y, t.flat), "slope": float(LinearRegression().fit(t[["p"]], t.y).coef_[0]), "total_pct": float((t.p.sum() / t.y.sum() - 1) * 100), "pos_pct": ((t.groupby("cpos").p.sum() / t.groupby("cpos").y.sum() - 1) * 100).round(2).to_dict()}
    q = t.copy(); q["bin"] = pd.qcut(q.p, 10, duplicates="drop"); o["deciles"] = q.groupby("bin", observed=True).agg(p=("p", "mean"), y=("y", "mean")).round(3).values.tolist()
    top = t.loc[t.groupby("sid").p.idxmax()]; has = t.groupby("sid").y.transform("sum") > 0; o["top_pick_right"] = float(t[has].loc[t[has].groupby("sid").p.idxmax()].y.mean()); o["flat_pick_right"] = float(t[has].sample(frac=1, random_state=1).sort_values("flat", kind="stable").groupby("sid").tail(1).y.mean())
    o["pass"] = bool(o["diff_ci"][1] < 0 and .9 <= o["slope"] <= 1.1 and abs(o["total_pct"]) <= tol and max(abs(v) for v in o["pos_pct"].values()) <= ptol); return o
R_["M1"], R_["M4a"] = passer("ev", 5, 10), passer("pp", 10, 15)
jp = pairs(P, TEST, FP, ["x60", "a60", "xa32", "xa34", "cr32", "cr34", "ga60"], ["a60", "ga60"]); M4 = cmp(jp, "xa34", "xa32", "n_a60"); M4["pass"] = M4["gain"] > 0 and M4["ci"][0] > -.01; R_["M4b"] = M4
ve, vp = "34" if R_["M1"]["pass"] and M2["pass"] else "32", "34" if R_["M4a"]["pass"] and M4["pass"] else "32"; R_["used"] = {"equal": ve, "power": vp}
M5 = cmp(j, "cr34", "cr32", "n_onoff"); M5["pass"] = M5["ci"][0] > -.02; R_["M5"] = M5; ve = ve if M5["pass"] else "32"; R_["used"]["equal"] = ve
# ---------- §33 V2-V4
es = pd.read_parquet(H / "data/es.parquet"); m = pd.concat(pd.read_parquet(H / f"data/min_{y}.parquet") for y in (2025, 2026)); m = m[m.game_id.isin(es.game_id)]
bx = box(["nhl_pid", "name", "side", "toi_s"], filters=[("game_id", "in", es.game_id.unique().tolist())]); last = lambda s: s.str.upper().str.replace(r"[^A-Z]", "", regex=True); es["k"] = last(es.name.str.split(",").str[0]); bx["k"] = last(bx.name.str.split().str[1:].str.join("")); es["toi_s"] = es.toi
q = bx.merge(es[["game_id", "k", "toi_s", "pp", "ev"]], on=["game_id", "k", "toi_s"]).drop_duplicates(["game_id", "nhl_pid"]).merge(m, left_on=["game_id", "nhl_pid"], right_on=["game_id", "pid"]); dd = (q.pp_s - q.pp).abs(); R_["V2"] = {"rows": len(q), "of": len(es), "within10": float((dd <= 10).mean()), "exact2": float((dd <= 2).mean()), "total_pct": float((q.pp_s.sum() / q.pp.sum() - 1) * 100), "worst": q.assign(d=q.pp_s - q.pp).loc[dd.nlargest(5).index, ["game_id", "name", "pp", "pp_s"]].values.tolist()}; R_["V2"]["pass"] = R_["V2"]["within10"] >= .95 and abs(R_["V2"]["total_pct"]) <= 1
own = pd.read_parquet(H / "data/pp_raw.parquet", columns=["season", "game_id", "event_player_1_id", "target", "regular"]); allpp = g[((g.home_skaters > g.away_skaters) == (g.event_team_abbr == g.home_abbr)) & (g.home_skaters != g.away_skaters) & (np.minimum(g.home_skaters, g.away_skaters) <= 4)]
c = allpp.astype({"event_player_1_id": int}).groupby(["season", "event_player_1_id"]).size().rename_axis(["season", "nhl_pid"]); d = bb.pp_goals.sub(c, fill_value=0); act = d[(bb.pp_goals.reindex(d.index).fillna(0) > 0) | (c.reindex(d.index).fillna(0) > 0)]; R_["V3"] = {"equal_all": float((d == 0).mean()), "equal_among_scorers": float((act == 0).mean()), "goals": [int(c.sum()), int(bb.pp_goals.sum())], "off": act[act != 0].to_dict().__repr__()[:300], "pass": bool((d == 0).mean() >= .99)}
res = {}
for h in (50, 100, 200, 400): P["_"] = shrink(P.xG + P["xA" + vp], P, h); res[h] = r(pairs(P, HIST, FP, ["_"], ["ga60"]), "_", "n_ga60")
hh = max(res, key=res.get); P["cr"] = shrink(P.xG + P["xA" + vp], P, hh); P["crraw"] = P["cr" + vp]; jp = pairs(P, TEST, FP, ["cr", "crraw", "ga60", "x60"], ["ga60"]); V4 = {"h": hh, "grid": {k: round(v, 4) for k, v in res.items()}, "n": len(jp), "vs_unshrunk": cmp(jp, "cr", "crraw", "n_ga60"), "vs_raw_points": cmp(jp, "cr", "ga60", "n_ga60")}; V4["pass"] = V4["vs_unshrunk"]["r_new"] > 0 and V4["vs_unshrunk"]["r_new_ci"][0] > 0 and min(V4["vs_unshrunk"]["gain"], V4["vs_raw_points"]["gain"]) > -.02; R_["V4"] = V4
# ---------- V5 total against position average
def above(rate, w): g = [w.index.get_level_values(0), w.pos]; return (rate - (rate * w["min"]).groupby(g).transform("sum") / w["min"].groupby(g).transform("sum")) * w["min"] / w.gp / 60 * 82
E["cr"] = E["cr" + ve]; E["ev82"] = above(E.cr, E); E["pp82"] = above(P.cr, P).reindex(E.index).fillna(0); E["tot82"] = E.ev82 + E.pp82; E["gapg"] = (E.G + E.A1 + P.G + P.A1) / E.gp; j5 = pairs(E, TEST, FE, ["tot82", "ev82", "gapg", "x60"], ["gapg"]); V5 = cmp(j5, "tot82", "ev82", "n_gapg"); V5["pass"] = V5["ci"][0] > 0; V5["past_points_alone"] = round(r(j5, "gapg", "n_gapg"), 4); R_["V5"] = V5
E.to_parquet(H / "data/rates_ev.parquet"); P.to_parquet(H / "data/rates_pp.parquet"); json.dump(R_, open(H / "out/gates.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in R_.items() if k != "settings"}, indent=1, default=str)); print({k: (v["k"], v["w"]) for k, v in R_["settings"].items()})
