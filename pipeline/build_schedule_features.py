"""Schedule features on the games mart: rest days, back-to-backs, load.

    python build_schedule_features.py     # rewrites team_game.parquet with added columns

Run AFTER build_games_mart.py (reads data/mart/team_game.parquet). Adds per
team-game: rest_days (calendar days since the team's previous game; NaN =
first game of the window 1988+ with no prior), is_b2b (rest_days == 1),
games_last_7 (rolling 7-day game count excluding this game), and
rest_delta (own rest minus opponent rest, NaN-safe). Idempotent: always
recomputed from the pure mart, never incremental.
"""

import sys
from pathlib import Path

import pandas as pd

MART = Path(__file__).resolve().parent.parent / "hockey_mart" / "data" / "mart"
TG = MART / "team_game.parquet"


def main() -> None:
    tg = pd.read_parquet(TG).sort_values(["team_id", "game_date"]).reset_index(drop=True)

    g = tg.groupby("team_id")
    prev_date = g["game_date"].shift(1)
    tg["rest_days"] = (tg["game_date"] - prev_date).dt.days
    tg["is_b2b"] = tg["rest_days"] == 1
    tg["games_last_7"] = (
        tg.set_index("game_date").groupby("team_id")["id"]
        .rolling("7D").count().reset_index("team_id", drop=True).to_numpy() - 1
    )

    # opponent's rest: mirror-join on game_id (each game has exactly 2 rows)
    mirror = tg[["id", "team_id", "rest_days"]].rename(
        columns={"id": "id", "team_id": "opp_id", "rest_days": "opp_rest_days"})
    tg = tg.merge(
        tg[["id", "team_id", "rest_days"]].rename(
            columns={"team_id": "opp_id_join", "rest_days": "opp_rest_tmp"}),
        left_on=["id", "opp_id"], right_on=["id", "opp_id_join"], how="left")
    tg["rest_delta"] = tg["rest_days"] - tg["opp_rest_tmp"]
    tg = tg.drop(columns=["opp_id_join", "opp_rest_tmp"])

    tg.to_parquet(TG, index=False)
    print(f"team_game: {len(tg):,} rows with rest_days/is_b2b/games_last_7/rest_delta")
    print(tg["rest_days"].value_counts().sort_index().head(8).to_string())


if __name__ == "__main__":
    sys.exit(main())
