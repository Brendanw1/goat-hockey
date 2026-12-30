"""Full-season shot surface from the fastRhockey-nhl-data parquet (external,
verified 2026-11-16 — see RESULTS-HOCKEY §2 for the three-source identity
test and the safety protocol).

    python pipeline/build_shots_full.py
      -> data/export/web/shots_index.json        (every regular-season game + counts; the data date)
      -> data/export/web/shots/game_{gid}.json   (per-game normalized shots)
      -> data/export/web/shots_player/{id}.json  (one player's attempts, by league id, for his page;
                                                  written last by build_xg_surface.py, see
                                                  write_player_files)

Run build_xg_surface.py after this one: it fills the xg field on the game files,
then writes the per-player files from them, so a player's file carries what the
game files carry. The per-game and per-player files are not stamped one by one;
the index is their record.

Inputs: the corrected play-by-play folder below; the league schedule sweep
(data/raw_nhl/schedule_2025.pages.jsonl, for game dates); the box-score table
(data/mart/box_player_game.parquet, for the team each player dressed for); and
the league's own play-by-play (data/raw_nhl/nhl_plays_2025.pages.jsonl.zst,
for the situation of every attempt).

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
- Strength and the empty net come from the league's own play-by-play, which
  carries a situation code on every play. A penalty is what makes a power play
  or a penalty kill. A sixth attacker is neither: since 2026-12-30, on the
  owner's ruling, an attempt with an extra attacker on the ice and no penalty
  between the teams is labelled by its skater counts, 6v5 or 5v6, because no
  even-strength board counts it and the model scores none of them (4,594
  attempts of 2025-26: 3,430 by the team with six skaters, 1,164 by the team
  with five into its empty net). A penalty shot is even strength. The scraped code
  agrees with the league's skater counts wherever it is present, once turned
  round on a block labelled with the other team, but it is blank on 60% of
  attempts, it calls the 3,423 attempts by a team with six attackers a power
  play and the 1,242 by the team facing them shorthanded, and its empty-net
  flag misses 354 attempts shot at an empty net. It is the fallback only.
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
from docstamp import stamp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# The corrected play-by-play: the complete 2025-26 season, named by the season END year.
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl-v2"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web" / "shots"
POUT = OUT.parent / "shots_player"   # one player's attempts, for the shot map on his page
MART = ROOT / "hockey_mart" / "data" / "mart"
MAX_SANE_DIST = 105.0

TY = {"Goal": "goal", "Shot": "sog", "Missed Shot": "miss", "Blocked Shot": "block"}
LEAGUE_TYPES = {"goal": "Goal", "shot-on-goal": "Shot", "missed-shot": "Missed Shot", "blocked-shot": "Blocked Shot"}


def shooter_team(pid, gid, home, away, dressed):
    """The shooting team on a blocked shot: the team the named shooter dressed
    for in this game, or None when the box score does not list him."""
    if pd.isna(pid):
        return None
    t = dressed.get((gid, int(pid)))
    return t if t in (home, away) else None


def league_situations():
    """(game, period, clock, event) -> [(shooter id, situation code)] for the
    four attempt types, from the league's own play-by-play. The code is four
    digits: away goalies, away skaters, home skaters, home goalies."""
    sit = defaultdict(list)
    for line in raw_lines(ROOT / "hockey_mart" / "data" / "raw_nhl" / "nhl_plays_2025.pages.jsonl.zst"):
        r = json.loads(line)
        if r["nhl_id"] // 10_000 % 100 != 2 or r["periodDescriptor"]["periodType"] == "SO":
            continue
        ty = LEAGUE_TYPES.get(r["typeDescKey"])
        if ty is not None:
            d = r.get("details") or {}
            pid = d.get("shootingPlayerId")
            if pid is None:
                pid = d.get("scoringPlayerId")
            sit[(int(r["nhl_id"]), int(r["periodDescriptor"]["number"]), r["timeInPeriod"], ty)].append((pid, r["situationCode"]))
    return sit


def situation(code, shooter_is_home):
    """('EV', 'PP', 'SH', '6v5' or '5v6', net empty at the shooting end) from the league's
    situation code. A penalty is what makes a power play or a penalty kill. A sixth
    attacker is neither, and since 2026-12-30 it is a situation of its own, named by its
    skater counts (the owner's ruling): no even-strength board counts such an attempt and
    the model scores none of them, so calling it even strength made one word mean two
    things. With a penalty as well, 6 on 4 say, the penalty decides. The pulled goalie is
    reported beside it. The scraped code counts skaters only, which calls a 6-on-5 a power
    play and the other team shorthanded."""
    away_g, away_s, home_s, home_g = (int(c) for c in code)
    own, opp = (home_s, away_s) if shooter_is_home else (away_s, home_s)
    empty = (away_g if shooter_is_home else home_g) == 0
    if opp == 0:   # a penalty shot
        return "EV", empty
    if max(own, opp) > 5 and min(own, opp) >= 5 and abs(own - opp) <= 1:
        return f"{own}v{opp}", empty   # an extra attacker on the ice, and no penalty between the teams
    own, opp = min(own, 5), min(opp, 5)
    return ("PP" if own > opp else "SH" if own < opp else "EV"), empty


def situation_read(sit, key, pid, shooter_is_home):
    """The one reading the league's plays give for an attempt, or None when
    there is no play for it or two in the same second disagree."""
    plays = sit.get(key) or []
    if len(plays) > 1 and pid == pid:
        own = [p for p in plays if p[0] is not None and int(p[0]) == int(pid)]
        plays = own or plays
    reads = {situation(code, shooter_is_home) for _, code in plays}
    return reads.pop() if len(reads) == 1 else None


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
    shooters = set()
    anomalies = 0
    n_shots_total = 0
    n_goals_total = 0
    from_league = from_feed = 0
    sits = league_situations()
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
            strength, empty = None, None
            read = situation_read(sits, (gid, per, str(r["period_time"]), r["event"]),
                                  r["event_player_1_id"], shooter == home)
            if read is not None:
                strength, empty = read
                from_league += 1
            else:
                # No league play for this attempt, or two in the same second
                # that disagree. The scraped code follows the event team, which
                # is the blocking team on most blocks.
                strength = r["strength_code"]
                if ty == "block" and r["event_team_abbr"] != shooter and strength in ("PP", "SH"):
                    strength = "SH" if strength == "PP" else "PP"
                empty = bool(r["empty_net"]) if pd.notna(r["empty_net"]) else None
                from_feed += 1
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
                # the shooter's league id, so his page can find the attempt without a name match
                "pid": int(r["event_player_1_id"]) if pd.notna(r["event_player_1_id"]) else None,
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
                "str": strength,
                "en": empty,
            })
        n_shots_total += len(out_shots)
        n_goals_total += sum(1 for s in out_shots if s["ty"] == "goal")
        (OUT / f"game_{gid}.json").write_text(json.dumps({"shots": out_shots}, separators=(",", ":")))
        shooters.update(s["pid"] for s in out_shots if s["pid"])
        index.append({"id": int(gid), "date": dates.get(int(gid)),
                      "home": home, "away": away, "n": len(out_shots),
                      "goals": sum(1 for s in out_shots if s["ty"] == "goal")})
    index.sort(key=lambda g: (g["date"] or "", g["id"]))
    # The index carries the data date for itself and for every per-game file: it lists
    # each game with its date, so the check does not open 1,312 files to learn it.
    last_game = index[-1]["date"] if index else None
    (OUT.parent / "shots_index.json").write_text(json.dumps({
        "games": index,
        "season": f"2025-26 (regular season, {len(index):,} games)",
        **stamp(last_game, "final", 2025),
        "source": "fastRhockey-nhl-data parquet (scraped from api-web.nhle.com, the same league feed we pull directly); corrected set downloaded 2026-12-24",
        "validation": {
            "note": "Full-season shot surface. Direction per game-period from "
                    "shot-sign votes (§8 method; feed frame is period-rotated). "
                    "A block is attributed to the team the shooter dressed for, "
                    "and every attempt carries its shooter's strength: a sixth "
                    "attacker on the ice is its own situation, 6 on 5 or 5 on 6, "
                    "not a power play. "
                    "Shootout attempts are left out; a goal is never dropped for "
                    "distance, so empty-net goals appear from the shooter's own end. "
                    "Color bands are DISTANCE proxy; the hover value is GOAT xG v2 "
                    "where that model scores the attempt, and empty elsewhere.",
        },
    }, separators=(",", ":")))
    print(f"index: {len(index)} games | {n_shots_total:,} shots | {n_goals_total:,} goals | {anomalies} anomalies dropped | "
          f"strength from the league play-by-play on {from_league:,}, from the feed on {from_feed} | "
          f"{len(shooters):,} players with an attempt")
    return 0


def write_player_files() -> int:
    """shots_player/<league id>.json: one player's attempts, for the shot map on his
    page, read from the game files as they are on disk. Called by build_xg_surface.py
    after it has filled the hover value, so a player's file carries what the game files
    carry. Until 2026-12-30 the map on a player's page was a two-game pilot: the page
    could not read 1,312 game files for one man. Every file carries the season's data
    date, the same as the index. Returns the number of files."""
    index = json.loads((OUT.parent / "shots_index.json").read_text())
    last_game = index["games"][-1]["date"] if index["games"] else None
    by_player = defaultdict(list)
    for f in sorted(OUT.glob("game_*.json")):
        for s in json.loads(f.read_text())["shots"]:
            if s.get("pid"):
                by_player[int(s["pid"])].append(s)
    POUT.mkdir(parents=True, exist_ok=True)
    for stale in POUT.glob("*.json"):
        stale.unlink()
    st = stamp(last_game, "final", index.get("season_start"))
    for nhl, rows in sorted(by_player.items()):
        (POUT / f"{nhl}.json").write_text(json.dumps(
            {"nhl_pid": nhl, "name": rows[-1]["s"], **st, "shots": rows},
            separators=(",", ":")))
    return len(by_player)


if __name__ == "__main__":
    import sys
    sys.exit(main())
