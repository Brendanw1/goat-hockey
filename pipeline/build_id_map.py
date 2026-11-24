"""id_map — league player id -> BDL player id, so model and box rows can link.

Player pages are keyed by BDL id (players.json, built from the BDL registry).
The league's boxscores and shiftcharts, and every model built on them, carry
NHL ids. The two spaces share nothing (hazard #7). Until this table existed
the box-score, GAR and RAPM boards linked to /players/<NHL id>, which is a
404 for every row.

Matching is by name, because that is all the sources share:
  1. full name (shiftcharts) against the registry; a name two players share is
     settled by the player's current team when exactly one candidate fits
  2. otherwise the boxscore name ("C. McDavid"): first initial + surname
A player still left with several candidates, or with none, is unmapped.

    python pipeline/build_id_map.py        # rebuild from the marts on disk

build_box_mart.py calls build_map() itself, so the table is rebuilt before
the season docs are written.
"""

import json
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
MAP = MART / "id_map.parquet"


def norm(s) -> str:
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.lower().replace(".", "").replace("-", " ").split())


def build_map(box: pd.DataFrame) -> dict[int, int | None]:
    """Every league id seen in the boxscores or the shiftcharts -> BDL id or
    None. `box` is the player-game frame (nhl_pid, name, team)."""
    reg = []
    for r in json.loads((WEB / "players.json").read_text())["players"]:
        parts = norm(r.get("name")).split()
        if len(parts) >= 2 and r.get("pid"):
            reg.append({"pid": r["pid"], "full": " ".join(parts), "last": parts[-1],
                        "initial": parts[0][0], "team": r.get("team")})
    by_full, by_last = defaultdict(list), defaultdict(list)
    for r in reg:
        by_full[r["full"]].append(r)
        by_last[r["last"]].append(r)

    shifts = pd.read_parquet(MART / "shifts.parquet", columns=["pid", "name"])
    shifts = shifts[shifts["pid"].notna()]
    full_name = shifts.groupby("pid")["name"].first().to_dict()

    box_cur = box[box["nhl_pid"].notna()].sort_values(["season", "game_id"])
    box_name = box_cur.groupby("nhl_pid")["name"].last().to_dict()
    box_team = box_cur.groupby("nhl_pid")["team"].last().to_dict()

    def by_team(cands, team):
        return [c for c in cands if team and c["team"] == team] or cands

    out = {}
    for pid in sorted(set(full_name) | set(box_name)):
        pid = int(pid)
        team = box_team.get(pid)
        cands = by_full.get(norm(full_name.get(pid)), [])
        if len(cands) > 1:
            cands = by_team(cands, team)
        if len(cands) != 1:
            parts = norm(box_name.get(pid)).split()
            alt = [c for c in by_last.get(parts[-1], []) if c["initial"] == parts[0][0]] \
                if len(parts) >= 2 else []
            if len(alt) > 1:
                alt = by_team(alt, team)
            if len(alt) == 1:
                cands = alt
        out[pid] = cands[0]["pid"] if len(cands) == 1 else None
    return out


def write_map(mapping: dict[int, int | None]) -> None:
    MART.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame({"nhl_pid": list(mapping), "bdl_pid": [mapping[k] for k in mapping]})
    frame.dropna(subset=["bdl_pid"]).astype("int64").to_parquet(MAP, index=False)


def load_map() -> dict[int, int]:
    """League id -> BDL id, mapped players only."""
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
