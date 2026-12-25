"""Reported, not gated: the two players, movement by position and under 25, chance, halves, finishing, rinks, movers."""
from rates import *
E = pd.read_parquet(H / "data/rates_ev.parquet"); P = pd.read_parquet(H / "data/rates_pp.parquet"); S = json.load(open(H / "out/gates.json"))["settings"]; K, WT = S["ev32"]["k"], S["ev32"]["w"]; KP, WP = S["pp32"]["k"], S["pp32"]["w"]; HH = 400; FL = {2025: 500, 2026: 250}
people = {r["nhl_pid"]: r for r in json.load(open(R / "hockey_mart/data/export/web/players.json"))["players"] if r["nhl_pid"]}
def age(i, y):
    b = (people.get(i) or {}).get("birth")
    if not b: return np.nan
    a, m, d = map(int, b[:10].split("-")); return y + 1 - a - ((1, 31) < (m, d))
def above(rate, w): g = [w.index.get_level_values(0), w.pos]; return (rate - (rate * w["min"]).groupby(g).transform("sum") / w["min"].groupby(g).transform("sum")) * w["min"] / w.gp / 60 * 82
out, tabs = {}, {}
for y in (2025, 2026):
    e, p = E.loc[y], P.loc[y]; t = e[["name", "team", "pos", "clubs", "gp", "eq_m", "pp_m", "G", "xG", "A1", "A2", "T", "TG", "V", "B", "x60", "xA32", "xa32", "xa34", "cr32", "cr34", "ev82", "pp82", "tot82"]].copy()
    for c in ("G", "xG", "A1", "A2", "xA32", "cr"): t["pp_" + c] = p[c]
    t["name"] = [(people.get(i) or {}).get("name") or n for i, n in t.name.items()]; t["age"] = [age(i, y) for i in t.index]; t = t[t.eq_m >= FL[y]]
    for n, c in (("now", "x60"), ("pass", "cr32"), ("passer", "cr34"), ("total", "tot82"), ("r_xa", "xa32"), ("r_pp", "pp_cr")): t[n] = t.groupby("pos")[c].rank(ascending=False, method="min")
    tabs[y] = t; o = {"n": len(t)}
    for k in [*POSL, "U25"]: q = t[t.age < 25] if k == "U25" else t[t.pos == k]; o[k] = {"players": len(q), "mean_move_passing": (q.now - q["pass"]).abs().mean(), "up": int((q.now > q["pass"]).sum()), "down": int((q.now < q["pass"]).sum()), "mean_move_total": (q.now - q.total).abs().mean(), "spearman": q.now.corr(q["pass"], method="spearman")}
    out[y] = o
# ---- chance: games resampled
m = pd.concat(pd.read_parquet(H / f"data/min_{y}.parquet") for y in (2025, 2026)).rename(columns={"eq_s": "ev_m", "pp_s": "ppm"}); goals = pd.read_parquet(H / "data/goals.parquet"); g = {}
for st, f in (("ev", "ev.parquet"), ("pp", "pp.parquet")):
    s = pd.read_parquet(H / "data" / f, columns=["season", "game_id", "event_idx", "target", "xg", "event_player_1_id"]); s = s[(s.season >= 2025) & (s.game_id // 10_000 % 100 == 2)]; z = s[s.target == 1].merge(goals[["game_id", "event_idx", "event_player_2_id", "event_player_3_id"]], on=["game_id", "event_idx"], how="left")
    a = [z[z[c].notna()].astype({c: int}).groupby(["season", "game_id", c]).size().rename(n).rename_axis(["season", "game_id", "pid"]) for c, n in (("event_player_2_id", "A1"), ("event_player_3_id", "A2"))]
    o = s[s.event_player_1_id.notna()].astype({"event_player_1_id": int}).groupby(["season", "game_id", "event_player_1_id"]).agg(xG=("xg", "sum"), G=("target", "sum")).rename_axis(["season", "game_id", "pid"]); c = pd.read_parquet(H / f"data/pass_{st}.parquet"); c = c[c.season >= 2025].groupby(["season", "game_id", "cand"]).agg(T=("xg", "sum"), TG=("target", "sum")).rename_axis(["season", "game_id", "pid"])
    g[st] = m.set_index(["season", "game_id", "pid"])[["ev_m" if st == "ev" else "ppm"]].set_axis(["min"], axis=1).join([o, *a, c]).fillna(0); g[st]["min"] /= 60; g[st]["gp"] = 1
def draw(y, wt):
    r = {}
    for st, k, w_ in (("ev", K, WT), ("pp", KP, WP)):
        d = g[st].loc[y]; q = d.mul(wt.reindex(d.index.get_level_values(0)).to_numpy(), axis=0).groupby(level=1).sum(); q = q.loc[q.index.isin(E.loc[y].index)]; q.index = pd.MultiIndex.from_product([[y], q.index]); q["pos"] = E.pos.reindex(q.index); q["x"] = q.xG + xa32(q, k, w_); r[st] = q
    e, p = r["ev"], r["pp"]; e["cr"] = e.x / e["min"].clip(lower=1) * 60; p["cr"] = shrink(p.x, p, HH); return pd.DataFrame({"now": e.xG / e["min"].clip(lower=1) * 60, "pass": e.cr, "total": above(e.cr, e) + above(p.cr, p), "pp": p.cr, "min": e["min"], "ga": (e.G + e.A1) / e["min"].clip(lower=1) * 60, "pos": e.pos}).loc[y]
rng = np.random.default_rng(35)
for y in (2025, 2026):
    ids = g["ev"].loc[y].index.get_level_values(0).unique(); base = draw(y, pd.Series(1., ids)); t = tabs[y]; chk = (base["pass"].reindex(t.index) - t.cr32).abs().max(), (base.total.reindex(t.index) - t.tot82).abs().max(); out[y]["rebuild_gap"] = chk; B = {c: [] for c in ("now", "pass", "total")}
    for _ in range(400):
        d = draw(y, pd.Series(np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids)).astype(float), ids)).reindex(t.index)
        for c in B: B[c].append(d.groupby(t.pos)[c].rank(ascending=False, method="min").to_numpy())
    for c in B: q = np.nanpercentile(np.array(B[c]), [10, 90], axis=0); t[c + "_lo"], t[c + "_hi"] = q
    out[y]["rank_range_80pct_median_width"] = {c: {k: float((t[c + "_hi"] - t[c + "_lo"])[t.pos == k].median()) for k in POSL} for c in B}
ids = np.sort(g["ev"].loc[2025].index.get_level_values(0).unique()); h = len(ids) // 2; a, b = draw(2025, pd.Series(1., ids).where(ids < ids[h], 0.)), draw(2025, pd.Series(1., ids).where(ids >= ids[h], 0.)); j = a.join(b, rsuffix="_n"); j = j[(j["min"] >= 250) & (j.min_n >= 250)]; c_ = lambda x: x - x.groupby(j.pos).transform("mean"); out["halves"] = {"n": len(j), **{f"{c}_repeat": c_(j[c]).corr(c_(j[c + "_n"])) for c in ("now", "pass", "total", "ga")}, **{f"{c}_to_points": c_(j[c]).corr(c_(j.ga_n)) for c in ("now", "pass", "ga")}}
# ---- rinks
z = goals[(goals.season >= 2022) & goals.period_type.isin(["REGULAR", "OVERTIME"]) & (goals.home_skaters == goals.away_skaters)]; q = z.assign(a1=z.event_player_2_id.notna(), a2=z.event_player_3_id.notna()).groupby("home_abbr").agg(n=("a1", "size"), a1=("a1", "mean"), a2=("a2", "mean")); q = q[q.n >= 200]; pa = {k: z[c].notna().mean() for k, c in (("a1", "event_player_2_id"), ("a2", "event_player_3_id"))}; out["rinks"] = {k: {"mean": pa[k], "sd": q[k].std(), "sd_if_chance": float(np.sqrt((pa[k] * (1 - pa[k]) / q.n).mean())), "low": q[k].idxmin() + f" {q[k].min():.3f}", "high": q[k].idxmax() + f" {q[k].max():.3f}"} for k in ("a1", "a2")}
# ---- players who changed clubs, 2010 on (later season's club differs, one club each year)
w = E.copy(); w["fl"] = w["min"]; J = pairs(w, range(2010, 2026), (500, 250), ["xa32", "xa34", "a60"], ["a60"]); tm = E.team; J["moved"] = [tm.get((r.y, r.pid)) != tm.get((r.y + 1, r.pid)) for r in J.itertuples()]; out["movers"] = {str(k): {"n": len(q), **{c: r(q, c, "n_a60") for c in ("xa32", "xa34", "a60")}} for k, q in J.groupby("moved")}
for y, t in tabs.items(): t.sort_values(["pos", "total"]).round(4).to_csv(H / f"out/table_{y}.csv")
json.dump(out, open(H / "out/report.json", "w"), indent=1, default=float); print(json.dumps(out, indent=1, default=float))
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 60)
for y, t in tabs.items():
    q = t[t.index.isin([8477934, 8471675])]; print(y); print(q.T.to_string())
    for k in POSL: print(y, k); print(t[t.pos == k].nsmallest(12, "pass")[["name", "age", "x60", "xa32", "cr32", "ev82", "pp82", "tot82", "now", "pass", "total", "passer", "pass_lo", "pass_hi"]].round(2).to_string(index=False))
