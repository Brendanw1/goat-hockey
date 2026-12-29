"""§14 component events mart — all-strength attempts + faceoffs + penalties
from the 17 fastRhockey seasons (the EV-only xG mart can't feed PP/PK/FAC/
PEN components).

    python pipeline/build_component_events.py
    -> hockey_mart/data/mart/component_events.parquet

Rows:
  kind=att  Shot/Goal/Missed/Blocked, ALL strengths (EV/PP/SH derived from
            skater counts; on-ice ids carried for the pooled design)
  kind=fc   Faceoff: p1 = winner, p2 = loser (event_team = winner's team)
  kind=pen  Penalty: p1 = committed-by, p2 = drawn-by (event_team =
            committing team)
"""

from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hockey_features import load_season  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# Corrected play-by-play, season labels checked against the game ids (ledger §25).
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl-v2"
MART = ROOT / "hockey_mart" / "data" / "mart"

ON = [f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]
KEEP = ["event", "period", "period_type", "game_id", "home_abbr", "away_abbr",
        "event_team_abbr", "home_skaters", "away_skaters",
        "event_player_1_id", "event_player_2_id", "x", "y", *ON]


def strength_of(r):
    hs, as_ = r["home_skaters"], r["away_skaters"]
    if pd.isna(hs) or pd.isna(as_):
        return "unk"
    if hs == as_:
        return "EV"
    et = r["event_team_abbr"]
    more = "home" if hs > as_ else "away"
    side = "home" if et == r["home_abbr"] else "away"
    return "PP" if side == more else "SH"


def main() -> int:
    frames = []
    for y in range(2010, 2026):
        d = load_season(y, KEEP)
        att = d[d["event"].isin(("Shot", "Goal", "Missed Shot", "Blocked Shot"))
                & (d["period_type"] != "SO")].copy()
        att["kind"] = "att"
        fc = d[d["event"] == "Faceoff"].copy()
        fc["kind"] = "fc"
        pen = d[d["event"] == "Penalty"].copy()
        pen["kind"] = "pen"
        frames += [att, fc, pen]
        print(f"  {y}-{y + 1}: att {len(att):,} fc {len(fc):,} pen {len(pen):,}", flush=True)
    ev = pd.concat(frames, ignore_index=True)
    ev["strength"] = ev.apply(strength_of, axis=1)
    ev = ev.drop(columns=["home_skaters", "away_skaters", "period_type"])
    ev["game_id"] = ev["game_id"].astype("int64")
    for c in ("event_player_1_id", "event_player_2_id", *ON):
        if c in ev.columns:
            ev[c] = pd.to_numeric(ev[c], errors="coerce").astype("Int64")
    # Written beside the live table and renamed into place, so an interrupted build
    # cannot leave a half-written table where the live one was.
    tmp = MART / "component_events.parquet.tmp"
    ev.to_parquet(tmp, index=False)
    tmp.replace(MART / "component_events.parquet")
    print(f"component_events.parquet: {len(ev):,} rows | "
          f"strength: {ev['strength'].value_counts().to_dict()} | "
          f"att: {(ev['kind'] == 'att').sum():,} fc {(ev['kind'] == 'fc').sum():,} "
          f"pen {(ev['kind'] == 'pen').sum():,}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
