"""§31 reported-not-gated part: by position and under 25. The repaired model failed Y2, so the published rate is
the live model over equal-strength minutes ("mid"); "old" is the live model over all minutes, "new" the rejected model. Writes out/analysis.json and out/table_*.csv."""
from common import *
from sklearn.metrics import roc_auc_score
ch = json.load(open(H / "out/fit.json"))["chosen"]; f = pd.read_parquet(H / "data/scored.parquet"); f = f[(f.empty_true == 0) & f.regular & f.event_player_1_id.notna()].copy()
f["pid"] = f.event_player_1_id.astype(int); f["N"] = f[f"xg_{ch}"]; f["L"] = f.xg_L
box = pd.read_parquet(MART / "box_player_game.parquet", filters=[("season", "in", [2025, 2026])]); box = box[(box.game_id // 10_000 % 100 == 2) & (box.toi_s > 0)].sort_values("game_id")
P = {r["nhl_pid"]: r for r in json.load(open(R / "hockey_mart/data/export/web/players.json"))["players"] if r["nhl_pid"]}
FL = {2025: (500, 500), 2026: (250, 200)}; POS = {"C": "Centers", "L": "Left wings", "R": "Right wings", "D": "Defensemen"}
def age(i, y):
    b = (P.get(i) or {}).get("birth")
    if not b: return np.nan
    by, bm, bd = map(int, b[:10].split("-")); return y + 1 - by - ((1, 31) < (bm, bd))
out, tab, gl = {}, {}, {}
for y in (2025, 2026):
    b = box[box.season == y]; w = b.groupby("nhl_pid").agg(name=("name", "last"), team=("team", "last"), pos=("pos", lambda p: p.mode().iloc[0]), gp=("game_id", "size"), pp=("pp_goals", "sum"), allg=("goals", "sum"))
    w["name"] = [(P.get(i) or {}).get("name") or n for i, n in w.name.items()]; w["age"] = [age(i, y) for i in w.index]
    m = pd.read_parquet(H / f"data/minutes_game_{y}.parquet").groupby("pid")[["all_s", "eq_s"]].sum() / 60
    d = f[f.season == y].join(w[["pos", "age"]], on="pid"); s = d.groupby("pid").agg(shots=("target", "size"), g=("target", "sum"), L=("L", "sum"), N=("N", "sum"))
    t = w[w.pos != "G"].join(m, how="inner").join(s).fillna({"shots": 0, "g": 0, "L": 0, "N": 0}); t = t[t.eq_s >= FL[y][0]]
    t["old"], t["mid"], t["new"], t["g60"] = t.L / t.all_s * 60, t.L / t.eq_s * 60, t.N / t.eq_s * 60, t.g / t.eq_s * 60
    for c in ("old", "mid", "new"): t["r_" + c] = t.groupby("pos")[c].rank(ascending=False, method="min")
    t["special"] = 1 - t.eq_s / t.all_s; tab[y] = t
    r = {"n": len(t), "through": str(b.game_id.max()), "pos": {}}
    for k in [*POS, "U25"]:
        q = d[d.age < 25] if k == "U25" else d[d.pos == k]; x = t[t.age < 25] if k == "U25" else t[t.pos == k]; mv, mo = x.r_old - x.r_mid, x.r_mid - x.r_new
        r["pos"][k] = {"shots": len(q), "goals": int(q.target.sum()), "xg_L": q.L.sum(), "xg_N": q.N.sum(), "auc_L": roc_auc_score(q.target, q.L), "auc_N": roc_auc_score(q.target, q.N), "players": len(x), "med_new": x.mid.median(), "med_old": x.old.median(),
            "mean_abs_move": mv.abs().mean(), "max_abs_move": int(mv.abs().max()), "moved10": int((mv.abs() >= 10).sum()), "up": int((mv > 0).sum()), "down": int((mv < 0).sum()), "rejected_model_would_move": mo.abs().mean(), "spearman": x.old.corr(x.mid, method="spearman"), "move_vs_special": mv.corr(x.special), "goals_minus_xg": float(q.target.sum() - q.L.sum())}
    top20 = {k: (set(t[t.pos == k].nsmallest(20, "r_old").index), set(t[t.pos == k].nsmallest(20, "r_mid").index)) for k in POS}; r["new_in_top20"] = {k: [t.name[i] for i in sorted(v - u, key=lambda i: t.r_mid[i])] for k, (u, v) in top20.items()}
    r["u25_share_top30"] = {k: int((t[(t.pos == k) & (t.r_mid <= 30)].age < 25).sum()) for k in POS}
    k = d[d.event_goalie_id.notna()].copy(); k["gid"] = k.event_goalie_id.astype(int); k = k.groupby("gid").agg(sa=("target", "size"), ga=("target", "sum"), L=("L", "sum"), N=("N", "sum")); k = w[w.pos == "G"].join(k, how="inner"); k = k[k.sa >= FL[y][1]]
    k["gs"], k["gs_old"] = k.L - k.ga, k.N - k.ga; k["r"], k["r_old"] = k.gs.rank(ascending=False, method="min"), k.gs_old.rank(ascending=False, method="min"); k["per1000"] = k.gs / k.sa * 1000; gl[y] = k
    r["goalies"] = {"n": len(k), "u25": int((k.age < 25).sum()), "r_live_rejected": k.gs.corr(k.gs_old), "mean_abs_move": (k.r - k.r_old).abs().mean(), "sum": k.gs.sum()}
    r["missing_age"] = t[t.age.isna()].name.tolist() + k[k.age.isna()].name.tolist(); out[y] = r
    t.sort_values(["pos", "r_mid"]).round(4).to_csv(H / f"out/table_skaters_{y}.csv"); k.sort_values("r").round(4).to_csv(H / f"out/table_goalies_{y}.csv")
a, b = tab[2025], tab[2026]; rng = np.random.default_rng(31); j = a.join(b[["mid", "new", "g60", "g", "eq_s", "N"]], rsuffix="_n", how="inner"); out["forward"] = {"n": len(j)}
def cc(q, c, t): return q[c].corr(q[t])
for k, q in [("all", j), *[(k, j[j.pos == k]) for k in POS], ("U25", j[j.age < 25])]:
    z = {"n": len(q), **{f"{c}_goals": cc(q, c, "g60_n") for c in ("old", "mid", "new", "g60")}, "mid_repeat": cc(q, "mid", "mid_n"), "goals_repeat": cc(q, "g60", "g60_n")}
    dif = [(lambda s: cc(s, "mid", "g60_n") - cc(s, "old", "g60_n"))(q.iloc[rng.integers(0, len(q), len(q))]) for _ in range(2000)]; z["gain_ci"] = np.percentile(dif, [2.5, 97.5]).tolist(); out["forward"][k] = z
g = gl[2025].join(gl[2026][["per1000"]], rsuffix="_n", how="inner"); out["goalie_repeat"] = {"n": len(g), "r": g.per1000.corr(g.per1000_n)}
j["jump"] = j.mid_n - j.mid; u = j[j.age < 25]; out["u25_change"] = {"n": len(u), "mean": u.jump.mean(), "older": j[j.age >= 25].jump.mean(), "up": u.nlargest(8, "jump")[["name", "pos", "mid", "mid_n", "g_n", "eq_s_n"]].round(3).values.tolist(), "down": u.nsmallest(5, "jump")[["name", "pos", "mid", "mid_n", "g_n", "eq_s_n"]].round(3).values.tolist()}
print(json.dumps(out, indent=1, default=float)); json.dump(out, open(H / "out/analysis.json", "w"), indent=1, default=float)
