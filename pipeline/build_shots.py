"""Build the shot-map surface from NHL-direct play-by-play (normalized).

    python pipeline/build_shots.py     # -> data/export/web/shots.json

Normalization (RESULTS-HOCKEY §8, finalized after live semantics probes):
- Coordinates are NHL-API feet-from-center (x ±100, y ±42, goal lines ±89),
  FIXED rink frame (proven: O-zone x-signs are unanimous per period and flip
  period-to-period exactly as teams swap ends).
- Attack direction: per (game, period, team), modal x-sign of that team's
  offensive-zone events (zoneCode=O) — unanimous in practice. Shots rotate
  180° when attacking -x, so everything attacks the +x net.
- Blocked shots: eventOwnerTeamId is the BLOCKING team (probe: owner-
  relative zoneCode D 167 vs O 24). The SHOOTING team is the opponent;
  normalize by the shooting team's attack sign. Block coordinates mark the
  BLOCK point, not the shooter — kept, rendered hollow.
- Distance/angle from the net-mouth center (89, 0). Anomalies (d > 105ft,
  physically impossible for a shot at the +x net) are dropped and logged.
- SO rounds excluded; REG + OT kept.
"""

import json
import math
from collections import Counter, defaultdict
import sys
from pathlib import Path
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as raw_lines  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "hockey_mart" / "data" / "raw_nhl"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
UA = {"User-Agent": "Mozilla/5.0 (compatible; goat-hockey/0.1)", "Accept": "application/json"}
TYPE_MAP = {"shot-on-goal": "sog", "goal": "goal", "missed-shot": "miss", "blocked-shot": "block"}
MAX_SANE_DIST = 105.0


def fetch_boxscore(nhl_id: int) -> dict:
    cache = RAW / "boxscores" / f"{nhl_id}.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists():
        return json.loads(cache.read_text())
    req = urllib.request.Request(f"https://api-web.nhle.com/v1/gamecenter/{nhl_id}/boxscore", headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        doc = json.loads(r.read())
    cache.write_text(json.dumps(doc))
    return doc


def box_maps(doc: dict):
    tid2abbr, pid2name = {}, {}
    for side in ("homeTeam", "awayTeam"):
        team = doc.get(side) or {}
        tid2abbr[team.get("id")] = team.get("abbrev")
    for side in (doc.get("playerByGameStats") or {}).values():
        for group in ("forwards", "defense", "goalies"):
            for pl in side.get(group, []) or []:
                if pl.get("playerId"):
                    pid2name[pl["playerId"]] = (pl.get("name") or {}).get("default", "")
    return (tid2abbr, pid2name,
            {"home": (doc.get("homeTeam") or {}).get("abbrev"),
             "away": (doc.get("awayTeam") or {}).get("abbrev"),
             "date": doc.get("gameDate"),
             "home_id": (doc.get("homeTeam") or {}).get("id"),
             "away_id": (doc.get("awayTeam") or {}).get("id")})


def attack_signs(events: list) -> dict:
    votes = defaultdict(Counter)
    for e in events:
        d = e.get("details") or {}
        x, zone, team = d.get("xCoord"), d.get("zoneCode"), d.get("eventOwnerTeamId")
        per = (e.get("periodDescriptor") or {}).get("number")
        if x is None or zone != "O" or team is None or per is None:
            continue
        votes[(per, team)][1 if x > 0 else -1] += 1
    return {k: c.most_common(1)[0][0] for k, c in votes.items()}


def main() -> None:
    plays = [json.loads(l) for l in raw_lines(RAW / "nhl_plays_2025.pages.jsonl")]
    by_game = defaultdict(list)
    for p in plays:
        by_game[p["nhl_id"]].append(p)

    games_doc, shots, anomalies = [], [], []
    for gid, events in sorted(by_game.items()):
        doc = fetch_boxscore(gid)
        tid2abbr, pid2name, meta = box_maps(doc)
        signs = attack_signs(events)
        pair = {meta["home_id"]: meta["home"], meta["away_id"]: meta["away"]}
        games_doc.append({"id": gid, "date": meta["date"], "home": meta["home"],
                          "away": meta["away"],
                          "label": f"{meta['away']} @ {meta['home']} — {meta['date']}"})
        for e in events:
            tk = e.get("typeDescKey")
            if tk not in TYPE_MAP:
                continue
            d = e.get("details") or {}
            per = e.get("periodDescriptor") or {}
            period, ptype = per.get("number"), per.get("periodType")
            if ptype == "SO":
                continue
            x, y = d.get("xCoord"), d.get("yCoord")
            owner = d.get("eventOwnerTeamId")
            if x is None or owner is None:
                continue
            # blocks: eventOwnerTeamId IS the shooting team (proven by
            # distance-sanity: owner-as-shooter 0/191 anomalies, inverted
            # 191/191 — the zoneCode D-dominance on blocks is a red herring)
            team_id, is_block = owner, tk == "blocked-shot"
            sign = signs.get((period, team_id), 1)
            nx, ny = (x, y) if sign > 0 else (-x, -y)
            dist = math.hypot(89 - nx, ny)
            if dist > MAX_SANE_DIST:
                anomalies.append({"g": gid, "p": period, "ty": tk, "raw_x": x, "d": round(dist, 1)})
                continue
            angle = abs(math.degrees(math.atan2(ny, 89 - nx)))
            shooter = d.get("shootingPlayerId") or d.get("scoringPlayerId")
            shots.append({
                "g": gid, "p": period, "t": tid2abbr.get(team_id, "?"),
                "s": pid2name.get(shooter, ""), "pid": shooter,
                "ty": TYPE_MAP[tk], "st": d.get("shotType"),
                "x": round(nx, 1), "y": round(ny, 1),
                "d": round(dist, 1), "a": round(angle, 1),
                "fl": sign < 0, "tm": e.get("timeInPeriod"),
            })
        games_doc[-1]["pct_flipped"] = round(100 * sum(1 for s in shots if s["g"] == gid and s["fl"])
                                             / max(1, sum(1 for s in shots if s["g"] == gid)), 1)

    doc_out = {
        "games": games_doc,
        "shots": shots,
        "anomalies": anomalies,
        "validation": {
            "note": "Pilot: 5 NHL-direct games (full plays backfill ~Thu). Attack "
                    "direction per game-period from O-zone event signs (unanimous; "
                    "fixed rink frame proven). Blocks: owner = shooting team "
                    "(distance-sanity proven 0/191 vs 191/191); block coords mark "
                    "the BLOCK point (hollow marks). Color bands are DISTANCE "
                    "proxy, not xG (Sunday). "
                    f"{len(anomalies)} anomalous >105ft events dropped.",
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "shots.json").write_text(json.dumps(doc_out, separators=(",", ":")))
    n_goal = sum(1 for s in shots if s["ty"] == "goal")
    dmax = max(s["d"] for s in shots)
    print(f"shots.json: {len(shots)} shots ({n_goal} goals), {len(games_doc)} games, "
          f"max dist {dmax:.0f}ft, {len(anomalies)} anomalies dropped")
    print("flip pct per game:", [(g["label"][:14], g["pct_flipped"]) for g in games_doc])


if __name__ == "__main__":
    main()
