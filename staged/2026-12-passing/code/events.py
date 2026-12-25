"""Shots with who was on the ice and who passed. Equal-strength shots are the §31 table scored by the live model;
power-play shots are built here from the same feature code with its equal-strength filter opened."""
from common import *
import hockey_features as hf, inspect, pyarrow.parquet as pq, joblib, lightgbm as lgb
src = inspect.getsource(hf.build_all); line = 'base = base[base["home_skaters"].fillna(5) == base["away_skaters"].fillna(5)]'; assert src.count(line) == 1
exec(src.replace(line, "pass"), hf.__dict__)
hf.EXT = EXT; hf.MART = D = H / "data"
def load(y, cols):
    have = set(pq.ParquetFile(raw(y)).schema.names); d = pq.read_table(raw(y), columns=[c for c in dict.fromkeys([*cols, "event", "game_id"]) if c in have]).to_pandas()
    d = d[d.event != "Change"].reset_index(drop=True); assert set(d.game_id.astype("int64") // 1_000_000) == {y}; d["season"] = y; return d
hf.load_season = load
ONICE = SIDES["home"] + SIDES["away"]
v = pd.read_parquet(XG / "data/xg_features_v66.parquet"); v = v[v.event.isin(["Shot", "Goal"]) & v.regular & (v.empty_true == 0)].reset_index(drop=True)
S = R / "hockey_mart/models/xg_suite/XG-G"; a = joblib.load(S / "model.joblib"); X = v[a["feats"]].copy()
for c, k in a["cat_dtypes"].items(): X[c] = pd.Categorical(X[c], categories=k)
v["xg"] = np.clip(a["iso"].predict(lgb.Booster(model_file=str(S / "model.txt")).predict(X)), 1e-4, 1 - 1e-4)
ev = v[["season", "game_id", "event_idx", "target", "xg", "event_team_abbr", "home_abbr", "away_abbr", "event_player_1_id", *[c for c in ONICE if c in v]]]; del X, v
pp, ast, chk = [], [], []
for y in range(2010, 2027):
    shifts(y).to_parquet(D / "shifts.parquet", index=False); hf.SEASON_FILES = [(y, raw(y).name)]; b = hf.build_all(verbose=False)
    home = b.event_team_abbr == b.home_abbr; b["own"], b["opp"] = np.where(home, b.home_skaters, b.away_skaters), np.where(home, b.away_skaters, b.home_skaters)
    b["empty_true"] = 1 - np.where(home, b.away_goalie_in.fillna(1), b.home_goalie_in.fillna(1)); b["regular"] = b.game_id // 10_000 % 100 == 2
    old = ev[ev.season == y]; q = b[b.event.isin(["Shot", "Goal"]) & b.regular & (b.empty_true == 0) & (b.home_skaters.fillna(5) == b.away_skaters.fillna(5))]; chk.append((y, len(old), len(q)))
    p = b[(b.own > b.opp) & (b.opp <= 4) & (b.opp >= 3) & b.event.isin(["Shot", "Goal"]) & (b.empty_true == 0)].copy(); p["man"] = (p.own.astype(int).astype(str) + "v" + p.opp.astype(int).astype(str)); p["man"] = p.man.where(p.man.isin(["5v4", "5v3", "4v3"]), "other"); pp.append(p)
    c = ["game_id", "event_idx", "event", "period_type", "event_team_abbr", "home_abbr", "home_skaters", "away_skaters", "event_player_1_id", "event_player_2_id", "event_player_3_id", *ONICE]
    have = set(pq.ParquetFile(raw(y)).schema.names); g = pq.read_table(raw(y), columns=[k for k in c if k in have], filters=[("event", "==", "Goal")]).to_pandas(); g["season"] = y; ast.append(g[(g.period_type != "SO") & (g.game_id // 10_000 % 100 == 2)])
    print(y, "equal-strength rows, §31 and rebuilt:", chk[-1][1:], "| power-play shots", len(p), "goals", int(p.target.sum()), flush=True)
os.remove(D / "shifts.parquet")
ev.to_parquet(D / "ev.parquet", index=False); pd.concat(pp, ignore_index=True).to_parquet(D / "pp_raw.parquet", index=False); pd.concat(ast, ignore_index=True).to_parquet(D / "goals.parquet", index=False)
