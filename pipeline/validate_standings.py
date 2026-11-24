"""§1 gate: reconstruct season 2026 standings from the games spine and
compare against the API's standings pull exactly.

    python validate_standings.py

Reads data/mart/team_season.parquet + data/raw/standings_2026.pages.jsonl.
Exit code 0 = PASS, 1 = FAIL. Prints the per-team diff table on failure and
applies the pre-declared exception rule (RESULTS-HOCKEY.md §1): mismatches
on games with start_time_utc within 4h of the standings pull are listed and
excluded, then re-judged.
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as raw_lines  # noqa: E402

MART = Path(__file__).resolve().parent.parent / "hockey_mart" / "data"
COLS = {"gp": "games_played", "w": "wins", "l": "losses", "otl": "ot_losses",
        "pts": "points", "gf": "goals_for", "ga": "goals_against", "gd": "goal_differential",
        "rw": "regulation_wins", "row": "regulation_plus_ot_wins"}


def main() -> int:
    ts = pd.read_parquet(MART / "mart" / "team_season.parquet")
    api = pd.DataFrame([{**{"team_id": r["team"]["id"], "team": r["team"]["tricode"]},
                         **{k: r[k] for k in COLS.values()}}
                        for r in map(json.loads, raw_lines(MART / "raw" / "standings_2026.pages.jsonl"))])
    recon = ts[ts["season"] == 2026]
    m = api.merge(recon[["team_id"] + list(COLS)], on="team_id")

    if len(m) != 32:
        print(f"FAIL: join produced {len(m)} teams, expected 32")
        return 1

    # pre-declared exception window: games started <4h before the standings pull
    pulled = pd.Timestamp("2026-11-15 15:35:00-08:00", tz="UTC").tz_convert(None)
    bad = []
    for col, api_col in COLS.items():
        diff = m[api_col] != m[col]
        if diff.any():
            for _, row in m[diff].iterrows():
                bad.append((row["team"], col, row[api_col], row[col]))
    if bad:
        # inspect candidate in-flight games (started within 4h before pull)
        tg = pd.read_parquet(MART / "mart" / "team_game.parquet")
        tg26 = tg[(tg["season"] == 2026) & ~tg["postseason"]]
        late = tg26[tg26["start_time_utc"].notna()
                    & (tg26["start_time_utc"].dt.tz_convert(None) >= pulled - pd.Timedelta(hours=4))
                    & (tg26["start_time_utc"].dt.tz_convert(None) <= pulled)]
        print(f"mismatches: {len(bad)} | games started within 4h before pull: {len(late)}")
        for t, c, a, r in bad:
            print(f"  {t}: {c} api={a} recon={r}")
        if len(late):
            print("exception rule available: re-run excluding late-starting games")
        return 1

    print("PASS: all 32 teams, 10 columns exact (GP W L OTL Pts GF GA GD RW ROW)")
    spot = m[["team", "games_played", "points", "regulation_wins"]] \
        .sort_values("points", ascending=False).head(5)
    print(spot.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
