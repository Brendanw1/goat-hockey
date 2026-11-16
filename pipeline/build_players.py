"""Build the player-profile surface: registry bios + shiftcharts usage +
leaderboard appearances + pilot shot counts.

    python pipeline/build_players.py     # -> data/export/web/players.json

Usage comes from the NHL-direct shiftcharts (games pulled so far — an
in-progress season; coverage stated honestly in the doc). Duration strings
"mm:ss" per shift; TOI summed per player per game. Leaderboard ranks come
from the leaders raw rows (regular season only). Shot counts from the
pilot shots doc (5 games — grows with the plays backfill).
"""

import json
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "hockey_mart" / "data" / "raw_nhl"
BDL_RAW = ROOT / "hockey_mart" / "data" / "raw"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"


def norm_name(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.lower().replace(".", "").replace("-", " ").split())


def parse_dur(s: str) -> int:
    """"mm:ss" -> seconds; already-numeric strings pass through."""
    try:
        mm, ss = s.split(":")
        return int(mm) * 60 + int(ss)
    except (ValueError, AttributeError):
        return 0


def main() -> None:
    # registry bios (BDL players pull — has birthplace + team tricode)
    bios = {}
    for line in open(BDL_RAW / "players_current.pages.jsonl"):
        r = json.loads(line)
        teams = r.get("teams") or []
        bios[r["id"]] = {
            "name": r.get("full_name"),
            "pos": r.get("position_code"),
            "shoots": r.get("shoots_catches"),
            "h": r.get("height_in_inches"),
            "w": r.get("weight_in_pounds"),
            "birth": r.get("birth_date"),
            "birthplace": r.get("birth_place"),
            "team": teams[-1].get("tricode") if teams else None,
        }

    # shiftcharts usage (NHL-direct, games pulled so far). NHL player ids are
    # a DIFFERENT id space than the BDL registry — shiftcharts rows carry
    # firstName/lastName + teamAbbrev, so usage keys by normalized name and
    # joins to registry bios by the same key.
    games_of = defaultdict(set)
    toi_s = defaultdict(int)
    shifts = defaultdict(int)
    game_toi = defaultdict(dict)  # norm name -> {nhl_id: toi_s}
    nhl_names = {}                # norm name -> display name
    nhl_teams = defaultdict(Counter)
    for line in open(RAW / "nhl_shiftcharts_2025.pages.jsonl"):
        r = json.loads(line)
        first, last = r.get("firstName"), r.get("lastName")
        if not first and not last:
            continue
        name = f"{first or ''} {last or ''}".strip()
        key = norm_name(name)
        nhl_names[key] = name
        if r.get("teamAbbrev"):
            nhl_teams[key][r["teamAbbrev"]] += 1
        sec = parse_dur(r.get("duration") or "")
        toi_s[key] += sec
        shifts[key] += 1
        games_of[key].add(r["nhl_id"])
        game_toi[key][r["nhl_id"]] = game_toi[key].get(r["nhl_id"], 0) + sec

    # leaderboard appearances (regular season)
    leader_rows = [json.loads(l) for l in open(BDL_RAW / "leaders.pages.jsonl")]
    appear = defaultdict(dict)  # pid -> {f"{season}_{type}": {rank, value}}
    by_cat = defaultdict(list)
    for r in leader_rows:
        if r.get("postseason") or r.get("scope") != "player":
            continue
        by_cat[f"{r['season']}_{r['type']}"].append((r["player"]["id"], r["value"]))
    for cat, entries in by_cat.items():
        entries.sort(key=lambda t: -t[1])
        for i, (pid, val) in enumerate(entries, 1):
            appear[pid][cat] = {"rank": i, "value": val}

    # pilot shot counts
    shots_doc = json.loads((OUT / "shots.json").read_text())
    shot_n = defaultdict(int)
    for s in shots_doc["shots"]:
        if s.get("pid"):
            shot_n[s["pid"]] += 1

    games_pulled = len({r["nhl_id"] for line in open(RAW / "nhl_shiftcharts_2025.pages.jsonl")
                        for r in [json.loads(line)]})
    today = date.today()
    bio_by_norm = {norm_name(b["name"]): (pid, b) for pid, b in bios.items() if b.get("name")}
    shot_by_norm = defaultdict(int)
    pid_to_norm_name = {}
    for s in shots_doc["shots"]:
        if s.get("s"):
            shot_by_norm[norm_name(s["s"])] += 1
    for r in leader_rows:
        if r.get("scope") == "player":
            pl = r["player"]
            pid_to_norm_name[pl["id"]] = norm_name(f"{pl.get('first_name','')} {pl.get('last_name','')}")

    players = []
    seen_keys = set()
    # registry players first (they carry bios + BDL pid for leaders/props joins)
    for pid, bio in bios.items():
        key = norm_name(bio["name"] or "")
        seen_keys.add(key)
        gp = len(games_of.get(key, ()))
        toi = toi_s.get(key, 0)
        if gp == 0 and pid not in appear:
            continue
        gtoi = sorted(game_toi.get(key, {}).items())
        team = bio.get("team") or (nhl_teams.get(key) and nhl_teams[key].most_common(1)[0][0])
        players.append({
            "pid": pid, "name": bio["name"], **{k: bio[k] for k in ("pos", "shoots", "h", "w", "birth", "birthplace")},
            "team": team,
            "age": (today - date.fromisoformat(bio["birth"])).days // 365 if bio.get("birth") else None,
            "usage": {
                "games": gp,
                "toi_min": round(toi / 60),
                "toi_pg": round(toi / 60 / gp, 1) if gp else None,
                "shifts": shifts.get(key, 0),
                "shift_pg": round(shifts.get(key, 0) / gp, 1) if gp else None,
                "avg_shift_s": round(toi / max(1, shifts.get(key, 1))),
                "games_covered": games_pulled,
            },
            "game_toi": [[g, round(t / 60, 1)] for g, t in gtoi[-15:]],
            "leaders": appear.get(pid, {}),
            "shots_pilot": shot_by_norm.get(key, 0),
        })
    # shiftcharts-only players (no registry/bio match) — usage + team only
    for key in games_of:
        if key in seen_keys or toi_s.get(key, 0) == 0:
            continue
        gp = len(games_of[key])
        players.append({
            "pid": None, "name": nhl_names.get(key, key), "pos": None, "shoots": None,
            "h": None, "w": None, "birth": None, "birthplace": None,
            "team": nhl_teams.get(key) and nhl_teams[key].most_common(1)[0][0],
            "age": None,
            "usage": {
                "games": gp,
                "toi_min": round(toi_s[key] / 60),
                "toi_pg": round(toi_s[key] / 60 / gp, 1),
                "shifts": shifts[key],
                "shift_pg": round(shifts[key] / gp, 1),
                "avg_shift_s": round(toi_s[key] / max(1, shifts[key])),
                "games_covered": games_pulled,
            },
            "game_toi": [[g, round(t / 60, 1)] for g, t in sorted(game_toi[key].items())[-15:]],
            "leaders": {}, "shots_pilot": 0,
        })
    players.sort(key=lambda p: -(p["usage"]["toi_min"] or 0))

    doc = {
        "season": 2025,
        "coverage": {"games_pulled": games_pulled, "note":
                     f"Usage from NHL-direct shiftcharts (league API): {games_pulled} "
                     "games incl. playoffs of the completed 2025-26 season. "
                     "Season totals, not partials."},
        "players": players,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "players.json").write_text(json.dumps(doc, separators=(",", ":")))
    with_toi = sum(1 for p in players if p["usage"]["games"] > 0)
    print(f"players.json: {len(players)} players ({with_toi} with shift usage, "
          f"{sum(1 for p in players if p['leaders'])} with leaderboard ranks), "
          f"{games_pulled} games coverage")
    top = players[0]
    print(f"TOI leader: {top['name']} — {top['usage']['toi_min']} min in "
          f"{top['usage']['games']} games")


if __name__ == "__main__":
    main()
