"""Plays parser — turns BDL NHL play-by-play rows into typed analysis frames.

    from plays_schema import plays_frame, corsi_events

    df = plays_frame(raw_rows)     # one row per play
    ce = corsi_events(df)          # shot-attempt events for Corsi/Fenwick/xG

Schema notes (from live probes, 2026-11-15; see KB data plan note):
- `order` is NOT stable — sort by (period, clock_seconds), never array pos.
- `details` is an open dict; shot events carry xCoord/yCoord/zoneCode/
  shotType; goals additionally carry scoringPlayerId + assist1/2PlayerId.
- `situation` carries skater counts + goalieInNetId (strength state);
  empty-net = away/home goalie slot null.
- `time_in_period` is "mm:ss" of a 20-minute clock; OT is 5:00, SO shots
  are shootout rounds (exclude from normal play flows).
- Coverage starts season 2010; box scores cover 2005+ (separate pull).
"""

import pandas as pd

PLAY_TYPES = ("goal", "shot-on-goal", "missed-shot", "blocked-shot", "faceoff",
              "hit", "takeaway", "giveaway", "penalty", "stoppage",
              "period-start", "period-end", "game-end", "delayed-penalty")
CORSI_TYPES = ("goal", "shot-on-goal", "missed-shot", "blocked-shot")
FENWICK_TYPES = ("goal", "shot-on-goal", "missed-shot")


def clock_seconds(t) -> float | None:
    """"mm:ss" -> seconds remaining->elapsed within a 20:00 period."""
    if t in (None, ""):
        return None
    try:
        mm, ss = str(t).split(":")
        return 20 * 60 - (int(mm) * 60 + int(ss))  # elapsed
    except ValueError:
        return None


def plays_frame(rows: list[dict]) -> pd.DataFrame:
    """Raw plays API rows -> typed frame. Keeps open `details` flattened to
    the fields that exist today; unknown ones survive in `details_json`."""
    recs = []
    for r in rows:
        d = r.get("details") or {}
        sit = r.get("situation") or {}
        recs.append({
            "game_id": r.get("game_id"),
            "period": r.get("period"),
            "period_type": r.get("period_type"),
            "clock_s": clock_seconds(r.get("time_in_period")),
            "type": r.get("type"),
            "event_team_id": d.get("eventOwnerTeamId"),
            "home_score": r.get("home_score"),
            "away_score": r.get("away_score"),
            "x": d.get("xCoord"), "y": d.get("yCoord"),
            "zone": d.get("zoneCode"), "shot_type": d.get("shotType"),
            "shooter_id": d.get("shootingPlayerId"),
            "scorer_id": d.get("scoringPlayerId"),
            "assist1_id": d.get("assist1PlayerId"),
            "assist2_id": d.get("assist2PlayerId"),
            "goalie_in_net_id": sit.get("goalieInNetId") if isinstance(sit, dict) else None,
            "home_skaters": sit.get("homeSkaters") if isinstance(sit, dict) else None,
            "away_skaters": sit.get("awaySkaters") if isinstance(sit, dict) else None,
            "details_json": d or None,
        })
    df = pd.DataFrame.from_records(recs)
    return df.sort_values(["game_id", "period", "clock_s"],
                          na_position="last").reset_index(drop=True)


def corsi_events(df: pd.DataFrame, fenwick: bool = False) -> pd.DataFrame:
    """Shot-attempt rows (Corsi = all attempts; fenwick=True drops blocks)."""
    types = set(FENWICK_TYPES if fenwick else CORSI_TYPES)
    ce = df[df["type"].isin(types)].copy()
    ce["is_goal"] = ce["type"] == "goal"
    return ce


def strength(df: pd.DataFrame) -> pd.Series:
    """5v5 / 5v4 / ... label from skater counts (away at home)."""
    return (df["away_skaters"].astype("Int64").astype(str) + "v"
            + df["home_skaters"].astype("Int64").astype(str))


# ---------- fixture: rows transcribed from the live 2026-11-15 probe ----------
FIXTURE = [
    {"game_id": 177203, "order": 1, "period": 1, "period_type": "REG",
     "time_in_period": "19:20", "type": "faceoff",
     "situation": {"homeSkaters": 5, "awaySkaters": 5, "goalieInNetId": 96},
     "home_score": 0, "away_score": 0,
     "details": {"eventOwnerTeamId": 53, "zoneCode": "D"}},
    {"game_id": 177203, "order": 2, "period": 2, "period_type": "REG",
     "time_in_period": "12:00", "type": "shot-on-goal",
     "situation": {"homeSkaters": 5, "awaySkaters": 4, "goalieInNetId": 96},
     "home_score": 0, "away_score": 0,
     "details": {"xCoord": -69, "yCoord": -23, "shotType": "snap", "zoneCode": "O",
                 "eventOwnerTeamId": 53, "shootingPlayerId": 198, "goalieInNetId": 96}},
    {"game_id": 177203, "order": 3, "period": 2, "period_type": "REG",
     "time_in_period": "08:44", "type": "blocked-shot",
     "situation": {"homeSkaters": 5, "awaySkaters": 4, "goalieInNetId": 85},
     "home_score": 0, "away_score": 0,
     "details": {"xCoord": 40, "yCoord": 15, "shotType": "wrist", "zoneCode": "O",
                 "eventOwnerTeamId": 6, "shootingPlayerId": 300}},
    {"game_id": 177203, "order": 4, "period": 3, "period_type": "REG",
     "time_in_period": "04:10", "type": "goal",
     "situation": {"homeSkaters": 5, "awaySkaters": 5, "goalieInNetId": 96},
     "home_score": 1, "away_score": 0,
     "details": {"xCoord": 66, "yCoord": -1, "shotType": "snap", "zoneCode": "O",
                 "eventOwnerTeamId": 53, "scoringPlayerId": 806,
                 "assist1PlayerId": 263, "assist2PlayerId": 193,
                 "goalieInNetId": 85}},
    {"game_id": 177203, "order": 5, "period": 4, "period_type": "OT",
     "time_in_period": "02:31", "type": "missed-shot",
     "situation": {"homeSkaters": 3, "awaySkaters": 3, "goalieInNetId": 85},
     "home_score": 1, "away_score": 0,
     "details": {"xCoord": 10, "yCoord": -60, "shotType": "slap", "zoneCode": "O",
                 "eventOwnerTeamId": 6, "shootingPlayerId": 300}},
]

if __name__ == "__main__":
    df = plays_frame(FIXTURE)
    print(df[["period", "clock_s", "type", "event_team_id", "x", "zone",
              "home_skaters", "away_skaters"]].to_string(index=False))
    ce = corsi_events(df)
    fen = corsi_events(df, fenwick=True)
    print(f"\ncorsi events: {len(ce)} | fenwick: {len(fen)} | strength labels: {sorted(set(strength(ce)))}")
    assert len(ce) == 4 and len(fen) == 3, "fixture counts off"
    assert df.iloc[0]["clock_s"] == 40 and df.iloc[1]["clock_s"] == 480, "clock parse off"
    assert df.iloc[3]["scorer_id"] == 806 and df.iloc[3]["assist1_id"] == 263
    assert strength(df.iloc[[1]]).iloc[0] == "4v5"
    print("fixture asserts: all pass")
