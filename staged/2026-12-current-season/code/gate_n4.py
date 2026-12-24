"""§30 N4: 2025-26 goals per team per period from the league's per-game stats against the old period file."""
import json, sys, subprocess
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(R / "pipeline")); H = R / "staged/2026-12-current-season"
import build_periods as B, build_games_mart as M
new = B.league_periods(2025)
old = []
for l in B.raw_lines(R / "hockey_mart/data/raw/team_periods_2025.pages.jsonl"):
    r = json.loads(l)
    if r["period_type"] == "REG" and r["period"] <= 3: old.append((r["game_id"], r["period"], r["team"]["id"], r["goals"], r["shots_on_goal"]))
old = pd.DataFrame(old, columns=["game_id", "period", "team_id", "goals", "sog"]).drop_duplicates(["game_id", "period", "team_id"])
gm = pd.read_parquet(M.OUT / "games.parquet") if (M.OUT / "games.parquet").exists() else M.load_games()
post = set(gm.loc[(gm.season == 2025) & gm.postseason, "id"]); old = old[~old.game_id.isin(post)]   # the new count is regular season only
print("games", new.game_id.nunique(), old.game_id.nunique(), "sample ids", new.game_id.iloc[0], old.game_id.iloc[0]); print(new.head(3).to_string())
def total(d): return d.groupby(["team_id", "period"])[["goals", "sog"]].sum()
if set(new.game_id) & set(old.game_id): j = new.merge(old, on=["game_id", "period", "team_id"], suffixes=("", "_old"), how="outer", indicator=True); print(j._merge.value_counts().to_dict(), "goal cells wrong", int((j.goals != j.goals_old).sum()), "sog cells differ", int((j.sog != j.sog_old).sum()))
a, b = total(new), total(old); k = a.join(b, rsuffix="_old", how="outer"); bad = k[k.goals != k.goals_old]
res = {"teams": int(k.index.get_level_values(0).nunique()), "cells": len(k), "wrong": len(bad), "sog_wrong": int((k.sog != k.sog_old).sum())}; print(res); print(bad.head(12).to_string())
if "--save" in sys.argv: g = json.load(open(H / "out/gates_30.json")); g["N4"] = res; json.dump(g, open(H / "out/gates_30.json", "w"), indent=1)
