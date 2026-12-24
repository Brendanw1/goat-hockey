"""Era analytics: per-season rates table from the games mart.

    python build_era_analytics.py     # writes data/mart/era_season.parquet + prints

One row per season (1988-2026, regular season only): GP, goals/game, home
win %, OT/SO/tie rates. The §3(b) gate reads this table.
"""

import sys
from pathlib import Path

import pandas as pd

MART = Path(__file__).resolve().parent.parent / "hockey_mart" / "data" / "mart"


def main() -> int:
    tg = pd.read_parquet(MART / "team_game.parquet")
    reg = tg[~tg["postseason"]]

    # fold team-games back to game level via the home-side rows
    games = reg[reg["is_home"]].copy()
    games["home_won"] = games["gf"] > games["ga"]
    games["total"] = games["gf"] + games["ga"]
    era = games.groupby("season").agg(
        gp=("id", "count"),
        gpg=("total", "mean"),            # both teams; was home goals x 2, which ran high
        home_win_pct=("home_won", "mean"),
        ot_rate=("is_ot", "mean"),
        so_rate=("is_so", "mean"),
        tie_rate=("tie_after_ot", "mean"),
    )
    era.to_parquet(MART / "era_season.parquet")
    cols = ["gp", "gpg", "home_win_pct", "ot_rate", "so_rate", "tie_rate"]

    # ---- §3(b) gate ----
    judged = era[era["gp"] >= 200]
    lo, hi = 0.48, 0.58
    bad = judged[(judged["home_win_pct"] < lo) | (judged["home_win_pct"] > hi)]
    pooled = 1 - (tg[(~tg["postseason"]) & tg["is_home"]]["gf"]
                  < tg[(~tg["postseason"]) & tg["is_home"]]["ga"]).mean()
    pooled = tg[(~tg["postseason"]) & tg["is_home"]].pipe(
        lambda d: (d["gf"] > d["ga"]).mean())
    ok_b = bad.empty and (lo <= pooled <= hi)
    print(era[cols].round(3).to_string())
    print(f"\n§3(b): seasons out of band {lo}-{hi}: {list(bad.index)} | "
          f"pooled home win% = {pooled:.3f} (band {lo}-{hi})")
    print(f"§3(b) verdict: {'PASS' if ok_b else 'FAIL'} (standing FAIL — superseded "
          f"by §3d pooled home points share; not an operational failure)")
    # exit code = artifact health (parquet written), NOT gate verdicts. The
    # §3(b) FAIL is historical (ledger §3d supersedes) and must not fail the
    # nightly refresh; gate re-judgment lives in the ledger.
    return 0 if (MART / "era_season.parquet").exists() else 1


if __name__ == "__main__":
    sys.exit(main())
