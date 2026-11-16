"""§3 judge: schedule-effect gates from RESULTS-HOCKEY.md §3.

    python judge_s3_schedule.py       # exit 0 = both gates PASS

(a) B2B gate: regular season, seasons >= 2006, games where exactly one
    team is on a back-to-back: B2B-team win% in (0.40, 0.49), n >= 1000.
(b) Home-ice gate: every season >= 200 games with home win% in
    (0.48, 0.58); pooled 1988-2026 in (0.51, 0.56).
"""

import sys
from pathlib import Path

import pandas as pd

MART = Path(__file__).resolve().parent.parent / "hockey_mart" / "data" / "mart"


def main() -> int:
    tg = pd.read_parquet(MART / "team_game.parquet")
    reg = tg[~tg["postseason"]]

    # (a) B2B disadvantage — asymmetric matchups only
    m = reg[reg["season"] >= 2006]
    sym = m[(m["is_b2b"] != m["opp_is_b2b"]) if "opp_is_b2b" in m else
            (m["is_b2b"] != m["opp_rest_tmp"].eq(1)) if False else None] if False else None
    # opponent b2b via rest_delta: exactly one side on b2b <=> rest_delta in (1, -1)
    asym = m[m["rest_delta"].abs() == 1]
    b2b_side = asym[asym["is_b2b"]]
    n = len(b2b_side)
    win_pct = (b2b_side["gf"] > b2b_side["ga"]).mean()
    ok_a = (0.40 <= win_pct <= 0.49) and n >= 1000

    # (b) home-ice era gate
    era = pd.read_parquet(MART / "era_season.parquet")
    judged = era[era["gp"] >= 200]
    bad = judged[(judged["home_win_pct"] < 0.48) | (judged["home_win_pct"] > 0.58)]
    home = reg[reg["is_home"]]
    pooled = (home["gf"] > home["ga"]).mean()
    ok_b = bad.empty and (0.51 <= pooled <= 0.56)

    print(f"§3(a) B2B gate: n={n:,} asymmetric games | B2B-team win% = {win_pct:.3f} "
          f"(band 0.40-0.49) -> {'PASS' if ok_a else 'FAIL'}")
    by_era = b2b_side.groupby(pd.cut(b2b_side["season"], [2005, 2010, 2015, 2021, 2027],
                                     labels=["2006-10", "2011-15", "2016-21", "2022-26"]))
    print((by_era.apply(lambda d: (d["gf"] > d["ga"]).mean(), include_groups=True)
           if hasattr(by_era, "apply") else by_era.win_pct).round(3).to_string())
    print(f"\n§3(b) home-ice gate: seasons out of band {list(bad.index)} | "
          f"pooled home win% = {pooled:.3f} -> {'PASS' if ok_b else 'FAIL'}")
    print(f"\n§3 overall: {'PASS' if ok_a and ok_b else 'FAIL'}")
    return 0 if (ok_a and ok_b) else 1


if __name__ == "__main__":
    sys.exit(main())
