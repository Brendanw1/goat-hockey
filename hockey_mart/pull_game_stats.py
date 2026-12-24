"""Team stats for each finished game: goals and shots by period, power plays, faceoffs.

    python hockey_mart/pull_game_stats.py            # the season in progress
    python hockey_mart/pull_game_stats.py 2025       # a finished season

One request per finished game not yet on disk, paced like nhl_direct.py. The file is
its own record of what has been pulled, so no receipt is written and a rerun after an
interruption picks up where it stopped. Exits non-zero if any game is still missing.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "pipeline"))
from nhl_direct import API_WEB, RAW, current_season, get  # noqa: E402
from rawio import lines, resolve  # noqa: E402


def slim(gid: int, d: dict) -> dict:
    def periods(rows):
        return [[p["periodDescriptor"]["number"], p["periodDescriptor"]["periodType"],
                 p["home"], p["away"]] for p in rows or []]
    return {"nhl_id": gid, "goals": periods((d.get("linescore") or {}).get("byPeriod")),
            "shots": periods(d.get("shotsByPeriod")),
            "stats": {s["category"]: [s["homeValue"], s["awayValue"]]
                      for s in d.get("teamGameStats") or []}}


def main() -> int:
    season = int(sys.argv[1]) if len(sys.argv) > 1 else current_season()
    out = RAW / f"game_stats_{season}.pages.jsonl"
    ids = sorted(int(json.loads(x).get("nhl_id") or json.loads(x)["id"])
                 for x in lines(RAW / f"boxscores_{season}.pages.jsonl"))
    have = {json.loads(x)["nhl_id"] for x in lines(out)} if resolve(out) else set()
    todo, missing = [g for g in ids if g not in have], []
    with open(out, "a") as f:
        for g in todo:
            try:
                row = slim(g, get(f"{API_WEB}/gamecenter/{g}/right-rail"))
                if not row["goals"]:
                    raise ValueError("no period scores")
            except Exception as e:  # noqa: BLE001 — one bad game must not lose the rest
                print(f"  {g}: {e}", flush=True)
                missing.append(g)
                continue
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            f.flush()
    print(f"game stats {season}: {len(ids)} games, {len(todo) - len(missing)} new, "
          f"{len(missing)} missing", flush=True)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
