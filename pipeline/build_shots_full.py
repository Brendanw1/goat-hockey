"""Full-season shot surface from the fastRhockey-nhl-data parquet (external,
verified 2026-11-16 — see RESULTS-HOCKEY §2 for the three-source identity
test and the safety protocol).

    python pipeline/build_shots_full.py
      -> data/export/web/shots_index.json     (1,260 games + counts)
      -> data/export/web/shots/game_{gid}.json (per-game normalized shots)

Semantics established by probe + distance-sanity on THIS file:
- event_team_abbr on Blocked Shot = the BLOCKING team (event_player_2_type
  = Blocker); the SHOOTER is the opponent, named in event_player_1. Shot
  direction therefore normalizes by the shooter's attack sign.
- Attack signs: per (game_id, period, shooter-team) modal x-sign of
  Shot/Goal events (self-anchoring: shots happen at the attacked net).
  The feed's x frame is period-rotated (verified: home-shot sign share
  does NOT flip across periods), so per-period votes are mandatory —
  no global frame exists. Their x_fixed is NOT attack-normalized either.
- Distance/angle recomputed from the normalized coordinates (their
  shot_distance/shot_angle carry the same frame problem).
- SO rounds excluded; REG + OT kept; d > 105 ft dropped as feed anomalies.
- xg = fastRhockey/hockeyR's external model value (carried through with
  attribution; our own xG model is §2-follow-up work).
"""

import json
import math
from collections import Counter, defaultdict
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as raw_lines  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web" / "shots"
MAX_SANE_DIST = 105.0

TY = {"Goal": "goal", "Shot": "sog", "Missed Shot": "miss", "Blocked Shot": "block"}


def main() -> int:
    df = pd.read_parquet(EXT / "play_by_play_2026.parquet")
    reg = df[(df["period_type"] != "SO") & df["event"].isin(TY)].copy()

    # attack votes per (game, period, team) from Shot/Goal only (self-anchoring)
    votes = defaultdict(Counter)
    core = reg[reg["event"].isin(("Shot", "Goal"))].dropna(subset=["x"])
    for (gid, per, team), grp in core.groupby(["game_id", "period", "event_team_abbr"]):
        votes[(gid, per, team)] = Counter(1 if x > 0 else -1 for x in grp["x"]).most_common(1)[0][0]

    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    anomalies = 0
    n_shots_total = 0
    n_goals_total = 0
    # game dates from our own schedule sweep (parquet carries no date column)
    dates = {}
    for line in raw_lines(ROOT / "hockey_mart" / "data" / "raw_nhl" / "schedule_2025.pages.jsonl"):
        r = json.loads(line)
        dates[int(r["nhl_id"])] = r.get("date")
    for gid, events in reg.groupby("game_id"):
        gid = int(gid)
        first = events.iloc[0]
        home, away = first["home_abbr"], first["away_abbr"]
        out_shots = []
        for _, r in events.iterrows():
            ty = TY[r["event"]]
            per = int(r["period"])
            shooter = r["event_team_abbr"]
            if ty == "block":
                # THIS dataset: event_team_abbr on blocks = the BLOCKING team
                # (distance-sanity: inverted 116/39,302 anomalies vs
                # owner-as-shooter 39,135 — inverted is correct here; note it
                # is the OPPOSITE of the raw league feed where owner = shooter)
                shooter = away if shooter == home else home
            x, y = r["x"], r["y"]
            if pd.isna(x) or pd.isna(y):
                continue
            sign = votes.get((gid, per, shooter))
            if sign is None:
                continue
            nx, ny = (x * sign), (y * sign)
            dist = math.hypot(89 - nx, ny)
            if dist > MAX_SANE_DIST:
                anomalies += 1
                continue
            angle = abs(math.degrees(math.atan2(ny, 89 - nx)))
            xg = r["xg"]
            out_shots.append({
                "g": int(gid), "p": per, "t": shooter,
                "s": str(r["event_player_1_name"]) if pd.notna(r["event_player_1_name"]) else "", "ty": ty,
                "st": str(r["secondary_type"]) if pd.notna(r["secondary_type"]) else None,
                "x": round(nx, 1), "y": round(ny, 1),
                "d": round(dist, 1), "a": round(angle, 1),
                "tm": str(r["period_time"]) if pd.notna(r["period_time"]) else None,
                "xg": round(float(xg), 3) if pd.notna(xg) else None,
                "str": str(r["strength_code"]) if pd.notna(r["strength_code"]) else None,
                "en": bool(r["empty_net"]) if pd.notna(r["empty_net"]) else None,
            })
        n_shots_total += len(out_shots)
        n_goals_total += sum(1 for s in out_shots if s["ty"] == "goal")
        (OUT / f"game_{gid}.json").write_text(json.dumps({"shots": out_shots}, separators=(",", ":")))
        index.append({"id": int(gid), "date": dates.get(int(gid)),
                      "home": home, "away": away, "n": len(out_shots),
                      "goals": sum(1 for s in out_shots if s["ty"] == "goal")})
    index.sort(key=lambda g: (g["date"] or "", g["id"]))
    (OUT.parent / "shots_index.json").write_text(json.dumps({
        "games": index,
        "season": "2025-26 (regular season, 1260 games)",
        "source": "fastRhockey-nhl-data parquet (scraped from api-web.nhle.com — same league feed we pull directly; verified event-identical on 5 games + 361-event triple identity)",
        "validation": {
            "note": "Full-season shot surface. Direction per game-period from "
                    "shot-sign votes (§8 method; feed frame is period-rotated). "
                    "Blocks attributed to the shooter (event_team_abbr is the "
                    "BLOCKER in this dataset — inverted vs the raw league feed). "
                    "Color bands are DISTANCE proxy; hover shows external-model "
                    "xG where present (attribution: fastRhockey/hockeyR model).",
        },
    }, separators=(",", ":")))
    print(f"index: {len(index)} games | {n_shots_total:,} shots | {n_goals_total:,} goals | {anomalies} anomalies dropped")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
