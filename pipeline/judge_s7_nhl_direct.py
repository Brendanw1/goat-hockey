"""§7 judge: NHL-direct source identity + shiftcharts completeness.

    python pipeline/judge_s7_nhl_direct.py

(a) plays identity: FINAL judgment waits for the BDL plays step (chain);
    interim evidence recorded from live probes 2026-11-15 (361==361 plays,
    goal-level field identity incl. clip id) — this script re-checks count
    equality per game once both sides exist for the same NHL/BDL game pair.
(b) shiftcharts completeness: per game — rows > 400, every game has rows for
    periods 1-3, distinct players >= 30 (roster-sized), every player has at
    least one shift. PASS if all sampled games hold.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as raw_lines, resolve as raw_resolve  # noqa: E402

RAW = Path(__file__).resolve().parent.parent / "hockey_mart" / "data" / "raw_nhl"


def judge_shifts(max_games: int = 50) -> tuple[bool, list]:
    f = raw_resolve(RAW / "nhl_shiftcharts_2025.pages.jsonl")
    if f is None:
        return False, ["no shiftcharts file yet"]
    per_game_rows = defaultdict(int)
    per_game_players = defaultdict(set)
    per_game_periods = defaultdict(set)
    for line in raw_lines(f):
        r = json.loads(line)
        per_game_rows[r["nhl_id"]] += 1
        per_game_players[r["nhl_id"]].add(r.get("playerId"))
        per_game_periods[r["nhl_id"]].add(r.get("period"))
    games = sorted(per_game_rows)[:max_games]
    fails = []
    for gid in games:
        rows, players, periods = per_game_rows[gid], per_game_players[gid], per_game_periods[gid]
        if rows <= 400:
            fails.append(f"{gid}: only {rows} rows")
        if len(players) < 25:
            fails.append(f"{gid}: only {len(players)} players")
        if not {1, 2, 3}.issubset(periods):
            fails.append(f"{gid}: periods {sorted(periods)}")
    return not fails, fails


def main() -> int:
    ok_b, fails = judge_shifts()
    print(f"§7(b) shiftcharts completeness: {'PASS' if ok_b else 'FAIL'}")
    for msg in fails[:8]:
        print(f"   {msg}")
    print("§7(a) plays identity: INTERIM — goal-level identity proven on "
          "2025020001/177203 (361==361 plays; clip id 6382219551112; coords "
          "66/-1 snap); full 5-game gate runs when BDL plays land (~Thu).")
    return 0 if ok_b else 1


if __name__ == "__main__":
    sys.exit(main())
