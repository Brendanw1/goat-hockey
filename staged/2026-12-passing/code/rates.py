"""One row per skater and season in each state, and the estimates of §32 and §34. Games without minutes are left out on both sides."""
from common import *
D = H / "data"; YR = range(2010, 2027); POSL = ["C", "L", "R", "D"]
def frames():
    m = pd.concat(pd.read_parquet(D / f"min_{y}.parquet") for y in YR); ok = set(m.game_id)
    b = box(["nhl_pid", "name", "team", "pos", "is_goalie", "toi_s"]); b = b[(b.game_id // 10_000 % 100 == 2) & ~b.is_goalie.astype(bool) & (b.toi_s > 0)].sort_values("game_id")
    who = b.groupby(["season", "nhl_pid"]).agg(name=("name", "last"), team=("team", "last"), pos=("pos", lambda p: p.mode().iloc[0]), clubs=("team", "nunique")).rename_axis(["season", "pid"])
    mm = m.groupby(["season", "pid"]).agg(gp=("game_id", "size"), all_m=("all_s", "sum"), eq_m=("eq_s", "sum"), pp_m=("pp_s", "sum"), team_eq=("team_eq", "sum"), team_pp=("team_pp", "sum")); mm[["all_m", "eq_m", "pp_m", "team_eq", "team_pp"]] /= 60
    W = who.join(mm, how="inner"); goals = pd.read_parquet(D / "goals.parquet"); out = {}
    for st, f in (("ev", "ev.parquet"), ("pp", "pp.parquet")):
        s = pd.read_parquet(D / f, columns=["season", "game_id", "event_idx", "target", "xg", "event_team_abbr", "event_player_1_id"]); s = s[s.game_id.isin(ok) & (s.game_id // 10_000 % 100 == 2)]
        own = s[s.event_player_1_id.notna()].astype({"event_player_1_id": int}).groupby(["season", "event_player_1_id"]).agg(G=("target", "sum"), xG=("xg", "sum")).rename_axis(["season", "pid"])
        g = s[s.target == 1].merge(goals[["game_id", "event_idx", "event_player_2_id", "event_player_3_id"]], on=["game_id", "event_idx"], how="left", validate="1:1")
        a = [g[g[c].notna()].astype({c: int}).groupby(["season", c]).size().rename(n).rename_axis(["season", "pid"]) for c, n in (("event_player_2_id", "A1"), ("event_player_3_id", "A2"))]
        c = pd.read_parquet(D / f"pass_{st}.parquet"); c = c[c.game_id.isin(ok)]; c["v"] = c.xg * c.p; c["b"] = c.target * c.p
        t = c.groupby(["season", "cand"]).agg(T=("xg", "sum"), TG=("target", "sum"), V=("v", "sum"), B=("b", "sum")).rename_axis(["season", "pid"])
        w = W.join([own, *a, t]).fillna({k: 0 for k in ("G", "xG", "A1", "A2", "T", "TG", "V", "B")}); w["min"] = w.eq_m if st == "ev" else w.pp_m
        tg = s[s.target == 1].groupby(["game_id", "event_team_abbr"]).size(); bb = b[["game_id", "nhl_pid", "team", "season"]].merge(m[["game_id", "pid"]], left_on=["game_id", "nhl_pid"], right_on=["game_id", "pid"])
        bb["tg"] = pd.MultiIndex.from_frame(bb[["game_id", "team"]]).map(tg.to_dict()); w["teamG"] = bb.fillna({"tg": 0}).groupby(["season", "pid"]).tg.sum().reindex(w.index); out[st] = w; out[st + "_teamgoals"] = (float(tg.sum()), float(bb.drop_duplicates(["game_id", "team"]).tg.sum()))
    return out
def xa32(w, k, wt):
    z = w.A1 + wt * w.A2; g = [w.index.get_level_values(0), w.pos]; m = z.groupby(g).transform("sum") / w.TG.groupby(g).transform("sum"); x = (z + k * m) / (w.TG + k) * w["T"]
    return x * w.A1.groupby(g).transform("sum") / x.groupby(g).transform("sum")
def xa34(w, k, wt):
    r = w.A1.groupby(level=0).transform("sum") / w.A2.groupby(level=0).transform("sum"); return (w.A1 + wt * w.A2 * r + k) / (w.B + wt * w.B + k) * w.V
def shrink(x, w, h):
    g = [w.index.get_level_values(0), w.pos]; m = x.groupby(g).transform("sum") / w["min"].groupby(g).transform("sum"); return (x + m * h) / (w["min"] + h) * 60
def pairs(w, first, floors, cols, tgt):
    """Season y joined to y+1; every column centred inside position and pair."""
    out = []
    for y in first:
        a, b = w.loc[y], w.loc[y + 1]; a, b = a[a["min"] >= floors[0]], b[b["min"] >= floors[1]]; j = a[["pos", *cols]].join(b[tgt].add_prefix("n_"), how="inner"); j["y"] = y; out.append(j.reset_index())
    j = pd.concat(out); c = [*cols, *["n_" + t for t in tgt]]; j[c] = j[c] - j.groupby(["y", "pos"])[c].transform("mean"); return j.dropna(subset=c)
def r(j, a, b): return float(np.corrcoef(j[a], j[b])[0, 1])
def boot(j, cols, tgt, n=2000, seed=34):
    """Correlation of each column with the target, resampling players; returns draws."""
    rng = np.random.default_rng(seed); u, ix = np.unique(j.pid, return_inverse=True); X = j[cols].to_numpy(float); t = j[tgt].to_numpy(float); out = np.empty((n, len(cols)))
    for i in range(n):
        q = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[ix].astype(float); q /= q.sum(); mx, mt = q @ X, q @ t; out[i] = (q @ ((X - mx) * (t - mt)[:, None])) / np.sqrt((q @ (X - mx) ** 2) * (q @ (t - mt) ** 2))
    return out
ci = lambda d: [round(float(v), 4) for v in np.percentile(d, [2.5, 97.5])]
