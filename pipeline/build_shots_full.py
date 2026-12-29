"""Full-season shot surface from the fastRhockey-nhl-data parquet (external,
verified 2026-11-16 — see RESULTS-HOCKEY §2 for the three-source identity
test and the safety protocol).

    python pipeline/build_shots_full.py
      -> data/export/web/shots_index.json     (every regular-season game + counts)
      -> data/export/web/shots/game_{gid}.json (per-game normalized shots)

Inputs: the corrected play-by-play folder below, the league schedule sweep
(data/raw_nhl/schedule_2025.pages.jsonl, for game dates) and the box-score
table (data/mart/box_player_game.parquet, for the team each player dressed for).

Until 2026-12-29 this read the older play-by-play folder, whose 2025-26 file
held only the first 1,260 of 1,312 regular-season games (ledger §25
application), and its shootout filter tested a period type that never occurs
("SO"), so shootout attempts were on the maps.

Semantics established by probe + distance-sanity on the earlier download,
and on 2026-12-29 on this one against the box-score table (which team each
player dressed for, in every game):
- event_player_1 on a Blocked Shot is the SHOOTER and event_player_2 the
  blocker, on every block. event_team_abbr is not fixed: the earlier download
  labelled every block with the blocking team, this one labels 3,836 of 43,664
  with the shooting team (those where the named blocker is the shooter's own
  teammate). So the label is not used for the team. The shooting team is the
  team the named shooter dressed for in that game, read from the league box
  scores. That agrees with the scraped on-ice lists on all 43,498 blocks where
  the shooter sits on exactly one list, and it also covers the 166 blocks with
  no list, a goaltender clearing the puck included. The rest take the team
  attacking the nearer net, which is right within 60 ft of it (99.5%) and
  unreliable at centre ice.
- strength_code follows the label (it reads PP when the labelled side has the
  extra skater). A block labelled with the other team is turned round, so every
  attempt carries its shooter's situation, as goals, shots on goal and misses
  already do. Checked against the skater counts on every block that carries a
  code: 9,505 in the earlier download, 17,534 here, no disagreement. The maps
  published before 2026-12-29 did not do this: a power-play shot that was
  blocked showed as shorthanded.
- Attack signs: per (game_id, period, shooter-team) modal x-sign of
  Shot/Goal events (self-anchoring: shots happen at the attacked net).
  The feed's x frame is period-rotated (verified: home-shot sign share
  does NOT flip across periods), so per-period votes are mandatory —
  no global frame exists. x_fixed is not used.
- Distance/angle recomputed from the normalized coordinates (their
  shot_distance/shot_angle carry the same frame problem).
- Regular season only, regulation and overtime: this folder holds the
  playoffs too, and shootout attempts are left out.
- No distance cap on goals, shots on goal and misses: 1,950 of them come from
  beyond 105 ft and the league files 1,923 of those in the shooter's own or the
  neutral zone (136 empty-net goals, the rest mostly dump-ins a goalie
  stopped). A block that far out is dropped: there the named shooter is the
  less reliable reading. About 0.3% of blocks sit past the centre line under
  their shooter; that is the residual the cap leaves.
- xg is written empty. The page labels every value in that field "GOAT xG v2",
  and the nightly (build_xg_surface.py) fills it where that model scores the
  attempt. This folder's xg was re-scored upstream and no model of ours reads
  it. Until 2026-12-29 it stayed on every attempt the nightly did not score.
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
# The corrected play-by-play: the complete 2025-26 season, named by the season END year.
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl-v2"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web" / "shots"
MART = ROOT / "hockey_mart" / "data" / "mart"
MAX_SANE_DIST = 105.0

TY = {"Goal": "goal", "Shot": "sog", "Missed Shot": "miss", "Blocked Shot": "block"}


def shooter_team(pid, gid, home, away, dressed):
    """The shooting team on a blocked shot: the team the named shooter dressed
    for in this game, or None when the box score does not list him."""
    if pd.isna(pid):
        return None
    t = dressed.get((gid, int(pid)))
    return t if t in (home, away) else None


def main() -> int:
    df = pd.read_parquet(EXT / "play_by_play_2026.parquet")
    # Regular season only. The shootout period is "SHOOTOUT" in this feed.
    reg = df[(df["game_id"].astype("int64") // 10_000 % 100 == 2)
             & (df["period_type"] != "SHOOTOUT") & df["event"].isin(TY)].copy()

    # which team each player dressed for, by game, from the league's own box scores
    box = pd.read_parquet(MART / "box_player_game.parquet", columns=["game_id", "nhl_pid", "team"])
    box = box[box["game_id"].astype("int64") // 1_000_000 == 2025].dropna(subset=["nhl_pid"])
    dressed = {(int(g), int(p)): t for g, p, t in box.itertuples(index=False)}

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
            x, y = r["x"], r["y"]
            if pd.isna(x) or pd.isna(y):
                continue
            if ty == "block":
                # The label names the blocker's team on most blocks and the
                # shooter's on the rest, so the team comes from the box score
                # instead (module docstring).
                shooter = shooter_team(r["event_player_1_id"], gid, home, away, dressed)
                if shooter is None:
                    # No list for this event: a block is made in front of the
                    # blocking team's own net, so take the team attacking the
                    # nearer net.
                    best = None
                    for t in (home, away):
                        s = votes.get((gid, per, t))
                        if s is not None:
                            d = math.hypot(89 - x * s, y * s)   # to the net this team attacks
                            if best is None or d < best[0]:
                                best = (d, t)
                    if best is None:
                        continue
                    shooter = best[1]
            sign = votes.get((gid, per, shooter))
            if sign is None:
                # A team that put nothing on net in this period has no reading of
                # its own. The two teams attack opposite ends.
                opp = votes.get((gid, per, away if shooter == home else home))
                if opp is None:
                    continue
                sign = -opp
            strength = r["strength_code"]
            if ty == "block" and r["event_team_abbr"] != shooter and strength in ("PP", "SH"):
                # The strength code follows the label. When that is the other
                # team, a power-play shot that was blocked is recorded as
                # shorthanded.
                strength = "SH" if strength == "PP" else "PP"
            nx, ny = (x * sign), (y * sign)
            dist = math.hypot(89 - nx, ny)
            # Long attempts are real. The league files 1,923 of the 1,950 goals, shots
            # on goal and misses beyond 105 ft in the shooter's own or the neutral
            # zone: 136 empty-net goals, and dump-ins from the own end that a goalie
            # stopped. Until 2026-12-29 all of these were dropped as feed anomalies,
            # which left nearly every empty-net goal off the maps.
            if ty == "block" and dist > MAX_SANE_DIST:
                anomalies += 1
                continue
            angle = abs(math.degrees(math.atan2(ny, 89 - nx)))
            out_shots.append({
                "g": int(gid), "p": per, "t": shooter,
                "s": str(r["event_player_1_name"]) if pd.notna(r["event_player_1_name"]) else "", "ty": ty,
                "st": str(r["secondary_type"]) if pd.notna(r["secondary_type"]) else None,
                "x": round(nx, 1), "y": round(ny, 1),
                "d": round(dist, 1), "a": round(angle, 1),
                "tm": str(r["period_time"]) if pd.notna(r["period_time"]) else None,
                # No external value is carried. The page labels every value in this
                # field "GOAT xG v2", and the nightly (build_xg_surface.py) fills it
                # where that model scores the attempt. Until 2026-12-29 the scraped
                # model's value stayed on every attempt the nightly did not score,
                # under the same label.
                "xg": None,
                "str": str(strength) if pd.notna(strength) else None,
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
        "season": f"2025-26 (regular season, {len(index):,} games)",
        "source": "fastRhockey-nhl-data parquet (scraped from api-web.nhle.com, the same league feed we pull directly); corrected set downloaded 2026-12-24",
        "validation": {
            "note": "Full-season shot surface. Direction per game-period from "
                    "shot-sign votes (§8 method; feed frame is period-rotated). "
                    "A block is attributed to the team the shooter dressed for, "
                    "and every attempt carries its shooter's strength. "
                    "Shootout attempts are left out; a goal is never dropped for "
                    "distance, so empty-net goals appear from the shooter's own end. "
                    "Color bands are DISTANCE proxy; the hover value is GOAT xG v2 "
                    "where that model scores the attempt, and empty elsewhere.",
        },
    }, separators=(",", ":")))
    print(f"index: {len(index)} games | {n_shots_total:,} shots | {n_goals_total:,} goals | {anomalies} anomalies dropped")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
