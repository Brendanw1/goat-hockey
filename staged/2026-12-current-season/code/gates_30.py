"""§30 N1-N3: the rebuild against the validated 2025-26 file and the league's own table."""
import json, sys
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(R / "pipeline"))
import build_games_mart as M
H = R / "staged/2026-12-current-season"; C = ["gp","w","l","otl","pts","gf","ga","rw","row"]; out = {}
def prep(g):
    for c in ("home_score","away_score"): g[c] = g[c].astype(int)
    g["game_date"] = pd.to_datetime(g["game_date"]); g["tie_after_ot"] = (g.period > 3) & (g.home_score == g.away_score)
    g["is_so"] = g.period == 5; g["is_ot"] = (g.period > 3) & ~g.is_so
    tg = M.team_game(g); return tg, M.team_season(tg).set_index("team_id")[C]
_, new = prep(M.league_games(2025))
old = pd.read_parquet(M.OUT / "team_season.parquet"); old = old[old.season == 2025].set_index("team_id")[C].loc[new.index]
out["N1"] = {"teams": len(new), "cells": int(new.size), "wrong": int((new.astype(int) != old.astype(int)).sum().sum())}
tg, cur = prep(M.league_games(2026))
ab = {json.loads(x)["id"]: json.loads(x)["tricode"] for x in M.raw_lines(M.RAW / "teams.pages.jsonl")}
cur.index = cur.index.map(ab)
d = json.load(open(H / "out/league_standings_2026-12-24.json"))["standings"]
off = pd.DataFrame([{ "t": t["teamAbbrev"]["default"], "gp": t["gamesPlayed"], "w": t["wins"], "l": t["losses"], "otl": t["otLosses"], "pts": t["points"], "gf": t["goalFor"], "ga": t["goalAgainst"], "rw": t["regulationWins"], "row": t["regulationPlusOtWins"], "l10": (t["l10Wins"], t["l10Losses"], t["l10OtLosses"]), "stk": f'{t["streakCode"]}{t["streakCount"]}'} for t in d]).set_index("t")
diff = cur.astype(int) != off.loc[cur.index, C].astype(int)
out["N2"] = {"teams": len(cur), "cells": int(diff.size), "wrong": int(diff.sum().sum()), "where": {t: list(diff.columns[r]) for t, r in diff.iterrows() if r.any()}}
bad = []
for tid, g in tg.sort_values(["game_date", "id"]).groupby("team_id"):
    code = ["W" if a > b else ("OT" if p > 3 else "L") for a, b, p in zip(g.gf, g.ga, g.period)]
    n = next((i for i, c in enumerate(reversed(code)) if c != code[-1]), len(code)); t = ab[tid]
    mine = ((code[-10:].count("W"), code[-10:].count("L"), code[-10:].count("OT")), f"{code[-1]}{n}")
    if mine != (off.l10[t], off.stk[t]): bad.append((t, mine, off.l10[t], off.stk[t]))
out["N3"] = {"teams": 32, "wrong": bad}
print(json.dumps(out, indent=1)); json.dump(out, open(H / "out/gates_30.json", "w"), indent=1)
