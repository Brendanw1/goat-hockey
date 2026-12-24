"""Run the original and the patched build_lines_mart.py without touching live
files, then check every pair's shared minutes against a per-second count."""
import importlib.util, json, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; STAGE = HERE.parent; REPO = STAGE.parent.parent
sys.path.insert(0, str(REPO / "pipeline"))
docs = {}
for tag, path in (("before", REPO / "pipeline/build_lines_mart.py"), ("after", HERE / "pipeline_patched/build_lines_mart.py")):
    spec = importlib.util.spec_from_file_location(tag, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.MART, m.WEB = STAGE / "data/mart_link", STAGE / f"data/web_{tag}"
    m.BDL_RAW = REPO / "hockey_mart/data/raw"
    # MART.parent.joinpath() in main() is a no-op, so redirecting is safe
    m.main(); docs[tag] = json.loads((m.WEB / "lines_xg.json").read_text())
live = json.loads((REPO / "hockey_mart/data/export/web/lines_xg.json").read_text())
print("original code reproduces the live file:", live == docs["before"])
(STAGE / "out/lines_xg.json").write_text(json.dumps(docs["after"], separators=(",", ":")))
# independent check: python sets of (game, period, second), no shared code
xg_games = set(pd.read_parquet(STAGE / "data/mart_link/xg_features_v65.parquet", columns=["game_id", "season"], filters=[("season", "==", 2025)]).game_id.astype(int))
sh = pd.read_parquet(STAGE / "data/mart_link/shifts.parquet", columns=["game_id", "period", "team", "pid", "name", "pos", "start_s", "end_s"], filters=[("game_id", ">=", 2025020000)])
box = pd.read_parquet(REPO / "hockey_mart/data/mart/box_player_game.parquet", columns=["nhl_pid", "is_goalie"])
gk = set(box[box.is_goalie.astype(bool)].nhl_pid)
sh = sh[sh.pid.notna() & ~sh.pid.isin(gk) & sh.game_id.isin(xg_games)]
import collections, unicodedata
def utf(s):
    try: return s.encode("latin1").decode("utf8")      # one name is stored double-encoded
    except UnicodeError: return s
fold = lambda s: "".join(c for c in unicodedata.normalize("NFD", utf(s)) if unicodedata.category(c) != "Mn")
board = [(fold(r["a"]), fold(r["b"])) for r in docs["after"]["pairs"]]
want = {n for p in board for n in p}
label = {int(p): fold(n) for p, n in sh.groupby("pid").name.first().items()}
count = collections.Counter()
for g, d in sh.groupby("game_id"):
    ice = collections.defaultdict(lambda: collections.defaultdict(set))
    for t, p, per, a, b in zip(d.team, d.pid.astype(int), d.period, d.start_s.astype(int), d.end_s.astype(int)):
        for s in range(a, b): ice[(per, s)][t].add(p)
    for v in ice.values():
        if len(v) == 2 and len({len(x) for x in v.values()}) == 1:
            for ps in v.values():
                on = sorted({label[p] for p in ps} & want)
                for m in range(len(on)):
                    for k in range(m + 1, len(on)): count[(on[m], on[k])] += 1
bad = 0
for r, pr in zip(docs["after"]["pairs"], board):
    t = count[tuple(sorted(pr))] / 60
    if abs(t - r["toi_min"]) > 0.51: bad += 1; print("MISMATCH", r, round(t, 1))
print("pairs", len(docs["before"]["pairs"]), "->", len(docs["after"]["pairs"]), "| mismatches", bad)
b = {(r["a"], r["b"]): r for r in docs["before"]["pairs"]}
a = {(r["a"], r["b"]): r for r in docs["after"]["pairs"]}
df = pd.DataFrame([{"pair": " / ".join(k), "min_before": b[k]["toi_min"], "min_after": a.get(k, {}).get("toi_min"), "xg60_before": b[k]["xg60_together"], "xg60_after": a.get(k, {}).get("xg60_together")} for k in b])
df.to_csv(STAGE / "out/period_fix_before_after.csv", index=False)
print(df.sort_values("xg60_after", ascending=False).to_string()); print("ratio", (df.min_before / df.min_after).describe())
