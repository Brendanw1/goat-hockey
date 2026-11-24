"""Linemates: shared on-ice time from the shifts mart (the RAPM unlock's
first descriptive product).

    python pipeline/build_linemates.py   # -> data/export/web/linemates.json

Per (game, period, team): skater shifts are intervals on the period clock;
between consecutive boundary times the active set is constant, so each
interval Δ adds to every unordered pair in the active set. Aggregated
season-wide per team (top pairs) and per player (top linemates).
Goalies excluded (pos = G). SO rounds excluded upstream.
"""

import json
from collections import defaultdict
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as raw_lines  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
BDL_RAW = ROOT / "hockey_mart" / "data" / "raw"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"


def main() -> None:
    df = pd.read_parquet(MART / "shifts.parquet")
    sk = df[(df["pos"] != "G") & df["pos"].notna()]

    pair_toi = defaultdict(int)          # (team, a, b) -> shared seconds (names sorted)
    player_toi_per = defaultdict(lambda: defaultdict(int))  # norm -> period -> s
    player_team = {}
    for (gid, per, team), grp in sk.groupby(["game_id", "period", "team"]):
        shifts = list(zip(grp["norm_name"], grp["start_s"], grp["end_s"]))
        bounds = sorted({t for _, s, e in shifts for t in (s, e)})
        for i in range(len(bounds) - 1):
            t0, t1 = bounds[i], bounds[i + 1]
            dt = t1 - t0
            if dt <= 0:
                continue
            active = [n for n, s, e in shifts if s <= t0 < e]
            if len(active) < 2:
                continue
            for a_i in range(len(active)):
                for b_i in range(a_i + 1, len(active)):
                    a, b = sorted((active[a_i], active[b_i]))
                    pair_toi[(team, a, b)] += dt
        for _, row in grp.iterrows():
            player_toi_per[row["norm_name"]][per] += row["dur_s"]
            player_team[row["norm_name"]] = team

    # player linemates from the pair table
    player_pairs = defaultdict(list)
    for (team, a, b), sec in pair_toi.items():
        player_pairs[a].append((b, sec, team))
        player_pairs[b].append((a, sec, team))

    # registry: norm -> pid (BDL) for page linking
    norm_pid = {}
    for line in raw_lines(BDL_RAW / "players_current.pages.jsonl"):
        r = json.loads(line)
        nn = " ".join((r.get("full_name") or "").lower().replace(".", "").replace("-", " ").split())
        norm_pid[nn] = r["id"]

    teams_doc = defaultdict(list)
    players_doc = {}
    for (team, a, b), sec in pair_toi.items():
        if sec >= 300:                    # ≥ 5 shared minutes to matter
            teams_doc[team].append({"a": a, "b": b, "toi_min": round(sec / 60, 1)})
    for team in teams_doc:
        teams_doc[team].sort(key=lambda x: -x["toi_min"])
        teams_doc[team] = teams_doc[team][:60]

    for norm, per_toi in player_toi_per.items():
        if norm not in player_team:
            continue
        mates = sorted(player_pairs.get(norm, []), key=lambda x: -x[1])[:6]
        players_doc[norm] = {
            "pid": norm_pid.get(norm),
            "team": player_team[norm],
            "toi_by_period": {f"p{k}": round(v / 60, 1) for k, v in sorted(per_toi.items())},
            "linemates": [{"name": m, "toi_min": round(sec / 60, 1)} for m, sec, _ in mates],
        }

    doc = {
        "season": "2025-26 (complete, incl. playoffs)",
        "method": "Shared on-ice time per (game, period, team) interval sweep over "
                  "league shiftcharts; goalies excluded; pairs ≥ 5 shared minutes.",
        "teams": dict(sorted(teams_doc.items())),
        "players": players_doc,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "linemates.json").write_text(json.dumps(doc, separators=(",", ":")))
    n_pairs = sum(len(v) for v in teams_doc.values())
    print(f"linemates.json: {len(teams_doc)} teams, {n_pairs} pair entries, {len(players_doc)} players")
    top = max(teams_doc.items(), key=lambda kv: kv[1][0]["toi_min"])
    print("biggest pair:", top[0], top[1][0], f"{top[1][0]['toi_min']} min")


if __name__ == "__main__":
    main()
