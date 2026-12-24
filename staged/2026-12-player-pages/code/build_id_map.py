"""id_map — league player id -> player-page id, so model and box rows can link.

Player pages are keyed by the registry (BDL) id. The league's boxscores and
shiftcharts, and every model built on them, carry NHL ids (hazard #7).

Until 2026-12-24 this matched on name, falling back to surname and first
initial. That sent Kevan Miller to K'Andre Miller's page and left about 300
players of 2025-26 without a page at all. Now:

  registry()       every person the registry data names: the players pull plus
                   the player object on each leaderboard row, which holds about
                   300 people the players pull lacks (Dylan Larkin is one).
  match_registry() registry person -> NHL id. Skaters: surname and birth date
                   (within a day: the two sources differ by one). Goalies have
                   no birth date on the league side here: full name among men
                   who have dressed as goalies, then initial and surname.
                   One NHL id per person; every fallback is printed.

A player the registry has never heard of gets his NHL id as page id. NHL ids
start at 8,000,000 and registry ids stop near 2,400,000, so they cannot clash.

build_players.py runs the match and stores `nhl_pid` on each page row; this
table is read straight from those rows, so there is one match, in one place.

    python pipeline/build_id_map.py        # rebuild from players.json
"""

import json
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import each_file as raw_each, lines as raw_lines  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
NHL_RAW = ROOT / "hockey_mart" / "data" / "raw_nhl"
BDL_RAW = ROOT / "hockey_mart" / "data" / "raw"
MAP = MART / "id_map.parquet"


def fix_name(s: str) -> str:
    """Some shift rows carry UTF-8 names decoded as Latin-1 (SlafkovskÃ½)."""
    try:
        return s.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        try:
            return s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return s


def norm(s) -> str:
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.lower().replace(".", "").replace("-", " ").split())


def registry() -> dict[int, dict]:
    """Registry id -> bio."""
    people = {}
    for line in raw_lines(BDL_RAW / "players_current.pages.jsonl"):
        r = json.loads(line)
        people[r["id"]] = r
    for line in raw_lines(BDL_RAW / "leaders.pages.jsonl"):
        r = json.loads(line)
        if r.get("scope") == "player":
            people.setdefault(r["player"]["id"], r["player"])
    return {pid: {
        "name": r.get("full_name"), "pos": r.get("position_code"),
        "shoots": r.get("shoots_catches"), "h": r.get("height_in_inches"),
        "w": r.get("weight_in_pounds"), "birth": r.get("birth_date"),
        "birthplace": r.get("birth_place"),
        "team": r["teams"][-1].get("tricode") if r.get("teams") else None,
    } for pid, r in people.items()}


def league_people(box: pd.DataFrame) -> dict[int, dict]:
    """NHL id -> name, birth date, position, hand, latest club. Birth date and
    hand are known only for skaters with an EDGE record."""
    box = box[box["nhl_pid"].notna()].sort_values(["season", "game_id"])
    people = {}
    for r in box.groupby("nhl_pid").last().reset_index().itertuples():
        people[int(r.nhl_pid)] = {"name": r.name, "pos": "G" if r.is_goalie else r.pos,
                                  "team": r.team, "birth": None, "shoots": None}
    shifts = pd.read_parquet(MART / "shifts.parquet", columns=["pid", "name"]).dropna()
    for pid, name in shifts.groupby("pid")["name"].last().items():
        people.setdefault(int(pid), {"pos": None, "team": None, "birth": None, "shoots": None})
        people[int(pid)]["name"] = fix_name(name)
    for f in raw_each(NHL_RAW, "edge_skater_detail_*.pages.jsonl"):
        for line in raw_lines(f):
            try:
                p = json.loads(line).get("player") or {}
            except json.JSONDecodeError:      # last line of a file being pulled
                continue
            if p.get("id") in people:
                people[p["id"]].update(
                    name=f"{p['firstName']['default']} {p['lastName']['default']}",
                    birth=p.get("birthDate"), shoots=p.get("shootsCatches"),
                    pos=p.get("position") or people[p["id"]]["pos"])
    return people


# Two goalies named Matt Murray, told apart by hand: born 1994 (Pittsburgh,
# Toronto, Seattle) and born 1998 (Dallas, Nashville).
BY_HAND = {201: 8476899, 2559: 8483575}


def match_registry(reg: dict[int, dict], league: dict[int, dict]) -> dict[int, int]:
    """Registry id -> NHL id."""
    day = lambda s: date.fromisoformat(s).toordinal()  # noqa: E731
    by_birth, goalie_full, goalie_short = defaultdict(list), defaultdict(list), defaultdict(list)
    for nhl, p in league.items():
        parts = norm(p["name"]).split()
        if p["pos"] == "G":
            goalie_full[" ".join(parts)].append(nhl)
            goalie_short[(parts[0][0], parts[-1])].append(nhl)
        elif p["birth"]:
            by_birth[(day(p["birth"]), parts[-1])].append(nhl)
    out = {}
    for pid, r in reg.items():
        parts = norm(r["name"]).split()
        if pid in BY_HAND:
            hit = [BY_HAND[pid]]
        elif r["pos"] == "G":
            hit = goalie_full.get(" ".join(parts), [])
            if not hit:
                hit = goalie_short.get((parts[0][0], parts[-1]), [])
                if len(hit) == 1:
                    print(f"  by initial and surname: {r['name']} -> {league[hit[0]]['name']} {hit[0]}")
        else:
            hit = [n for d in (-1, 0, 1) for n in by_birth.get((day(r["birth"]) + d, parts[-1]), [])] \
                if r["birth"] else []
        if len(hit) == 1:
            out[pid] = hit[0]
        else:
            print(f"  no league id: {r['name']} ({r['pos']}, born {r['birth']}), candidates {hit}")
    shared = [n for n, k in Counter(out.values()).items() if k > 1]
    if shared:
        raise SystemExit(f"two registry people matched one league id: {shared}")
    return out


def build_map(box: pd.DataFrame | None = None) -> dict[int, int | None]:
    """NHL id -> page id, from the pages that exist. With `box`, league ids
    that have no page are listed as None."""
    rows = json.loads((WEB / "players.json").read_text())["players"]
    if any("nhl_pid" not in r for r in rows):
        raise SystemExit("players.json has no nhl_pid; run pipeline/build_players.py first")
    linked = [(r["nhl_pid"], r["pid"]) for r in rows if r["nhl_pid"]]
    out = dict(linked)
    if len(out) != len(linked) or len(set(out.values())) != len(linked):
        raise SystemExit("players.json: a league id or a page id is used twice")
    if box is not None:
        for nhl in box["nhl_pid"].dropna().unique():
            out.setdefault(int(nhl), None)
    return out


def write_map(mapping: dict[int, int | None]) -> None:
    MART.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame({"nhl_pid": list(mapping), "bdl_pid": [mapping[k] for k in mapping]})
    frame.dropna(subset=["bdl_pid"]).astype("int64").to_parquet(MAP, index=False)


def load_map() -> dict[int, int]:
    """League id -> page id, mapped players only."""
    if not MAP.exists():
        return {}
    m = pd.read_parquet(MAP)
    return dict(zip(m["nhl_pid"].astype(int), m["bdl_pid"].astype(int)))


def main() -> int:
    box = pd.read_parquet(MART / "box_player_game.parquet")
    mapping = build_map(box)
    write_map(mapping)
    cur = box[box["season"] == box["season"].max()]["nhl_pid"].dropna().unique()
    mapped = sum(1 for p in cur if mapping.get(int(p)))
    print(f"id_map: {sum(1 for v in mapping.values() if v):,} of {len(mapping):,} league ids mapped | "
          f"current season {mapped:,} of {len(cur):,} players link to a player page")
    return 0


if __name__ == "__main__":
    sys.exit(main())
