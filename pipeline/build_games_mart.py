"""Build the games mart from the BDL NHL games spine.

    python build_games_mart.py            # read data/raw/games_*.pages.jsonl
                                          # write data/mart/{games,team_game,team_season}.parquet

One row per game in `games`; one row per TEAM-game in `team_game` (the
modeling table: points, result codes, OT/SO/tie flags, rest days later);
season summary in `team_season` (the standings reconstruction §1 judges).

Era scoring rules (NHL history, encoded — see RESULTS-HOCKEY.md §1):
- win 2 pts; RW = win in regulation (final period == 3); ROW = RW + OT
  wins (period in 4, 6+); SO win (period == 5) counts as a win, not ROW.
- loss beyond regulation: 1 pt (OTL) for seasons >= 2005 (shootout era)
  and 1999-2004 (OTL point era). Seasons <= 1998: OT loss = 0 pts.
- tie (period > 3, equal score): 1 pt each — only possible <= 2004.
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import each_file as raw_each, lines as raw_lines  # noqa: E402

MART = Path(__file__).resolve().parent.parent / "hockey_mart" / "data"
RAW = MART / "raw"
OUT = MART / "mart"


def load_games() -> pd.DataFrame:
    rows = []
    for f in raw_each(RAW, "games_*.pages.jsonl"):
        rows.extend(json.loads(line) for line in raw_lines(f))
    if not rows:
        raise SystemExit(f"no games files under {RAW}")
    df = pd.DataFrame(rows)
    # BDL nests team objects; keep the id (+tricode) only
    df["home_team"] = df["home_team"].map(lambda t: t["id"] if isinstance(t, dict) else t)
    df["away_team"] = df["away_team"].map(lambda t: t["id"] if isinstance(t, dict) else t)
    df["game_date"] = pd.to_datetime(df["game_date"])
    df["start_time_utc"] = pd.to_datetime(df["start_time_utc"], errors="coerce", utc=True)
    fin = df[df["status_state"] == "final"].copy()
    fin["total_goals"] = fin["home_score"] + fin["away_score"]
    fin["home_win"] = (fin["home_score"] > fin["away_score"]).astype(int)
    fin["tie_after_ot"] = ((fin["period"] > 3) & (fin["home_score"] == fin["away_score"]))
    fin["is_so"] = fin["period"] == 5
    fin["is_ot"] = (fin["period"] > 3) & ~fin["is_so"]
    return fin.reset_index(drop=True)


def team_game(games: pd.DataFrame) -> pd.DataFrame:
    """Two rows per game (home + away) with era-correct points."""
    parts = []
    for side in ("home", "away"):
        opp = "away" if side == "home" else "home"
        g = games.rename(columns={f"{side}_team": "team_id", f"{opp}_team": "opp_id",
                                  f"{side}_score": "gf", f"{opp}_score": "ga",
                                  f"{side}_sog": "sog"})[
            ["id", "season", "game_date", "start_time_utc", "postseason", "period",
             "team_id", "opp_id", "gf", "ga", "sog", "is_ot", "is_so", "tie_after_ot"]].copy()
        g["is_home"] = side == "home"
        parts.append(g)
    tg = pd.concat(parts, ignore_index=True)

    won = tg["gf"] > tg["ga"]
    lost = tg["gf"] < tg["ga"]
    drew = tg["gf"] == tg["ga"]
    tg["is_reg_win"] = won & (tg["period"] == 3)
    tg["is_row_win"] = won & (tg["period"] != 5)   # RW + OT wins (multi-OT incl.); SO excluded
    tg["result"] = pd.Series(pd.NA, index=tg.index, dtype="object")
    tg.loc[won, "result"] = "W"
    tg.loc[lost, "result"] = "L"
    tg.loc[drew & ~tg["tie_after_ot"], "result"] = "?EQ"   # sanity flag, must not exist
    tg.loc[drew & tg["tie_after_ot"], "result"] = "T"

    otl_point = tg["season"] >= 1999               # OTL point from 1999-2000 on
    tie_era = tg["season"] <= 2004                 # ties through 2003-04
    tg["points"] = 2 * won + (otl_point & lost & (tg["period"] > 3)) * 1 \
        + (tie_era & drew & tg["tie_after_ot"]) * 1
    return tg


def team_season(tg: pd.DataFrame) -> pd.DataFrame:
    reg = tg[~tg["postseason"]]
    ts = reg.groupby(["season", "team_id"], as_index=False).agg(
        gp=("id", "count"), pts=("points", "sum"),
        gf=("gf", "sum"), ga=("ga", "sum"),
        w=("is_reg_win", "size"))  # placeholder, replaced below
    wins = reg[reg["gf"] > reg["ga"]].groupby(["season", "team_id"]).size()
    # NHL convention: losses = REGULATION losses; OT/SO losses are the otl column
    losses = reg[(reg["gf"] < reg["ga"]) & (reg["period"] <= 3)].groupby(["season", "team_id"]).size()
    otl = reg[(reg["gf"] < reg["ga"]) & (reg["period"] > 3)].groupby(["season", "team_id"]).size()
    ties = reg[reg["gf"] == reg["ga"]].groupby(["season", "team_id"]).size()
    rw = reg[reg["is_reg_win"]].groupby(["season", "team_id"]).size()
    row_ = reg[reg["is_row_win"]].groupby(["season", "team_id"]).size()
    ts = ts.set_index(["season", "team_id"])
    ts["w"] = wins.reindex(ts.index).fillna(0).astype(int)
    ts["l"] = losses.reindex(ts.index).fillna(0).astype(int)
    ts["otl"] = otl.reindex(ts.index).fillna(0).astype(int)
    ts["t"] = ties.reindex(ts.index).fillna(0).astype(int)
    ts["rw"] = rw.reindex(ts.index).fillna(0).astype(int)
    ts["row"] = row_.reindex(ts.index).fillna(0).astype(int)
    ts = ts.reset_index()
    ts["gd"] = ts["gf"] - ts["ga"]
    return ts


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    games = load_games()
    tg = team_game(games)
    ts = team_season(tg)
    games.to_parquet(OUT / "games.parquet", index=False)
    tg.to_parquet(OUT / "team_game.parquet", index=False)
    ts.to_parquet(OUT / "team_season.parquet", index=False)
    print(f"games: {len(games):,} finals | team_game: {len(tg):,} | team_season: {len(ts):,} team-seasons")
    print(f"-> {OUT}")
