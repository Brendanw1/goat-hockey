"""NHL-direct pulls — the league's own open APIs, no key, no trial window.

    python nhl_direct.py --schedule 2025        # season -> NHL game ids (schedule sweep)
    python nhl_direct.py --plays 2025           # play-by-play per game (games from --schedule)
    python nhl_direct.py --shifts 2025          # SHIFTCHARTS per game (the RAPM unlock)
    python nhl_direct.py --club-schedule 2026  # in-progress season: games WITH scores (32 requests)
    python nhl_direct.py --boxscores 2026      # gamecenter boxscore per finished game
    python nhl_direct.py --pilot                # schedule 2025 + plays/shifts for 5 games (§7 gate)

Sources (provenance in KB + RESULTS-HOCKEY §7):
  api-web.nhle.com/v1/...          schedule, gamecenter play-by-play (2010+),
                                   gamecenter boxscore — the same feed BDL proxies
                                   (clip ids/coordinates proven identical)
  api.nhle.com/stats/rest/en/...   shiftcharts (per game, ~856 rows) — ON-ICE
                                   LINEUPS, the data BDL cannot provide

Pacing: PAUSE 1.2s (~50 req/min) — the league API is open but we stay
polite. NHL player ids are NOT BDL ids; crosswalk by name (KB data plan).
Storage mirrors the BDL layout: data/raw_nhl/<name>.pages.jsonl(+zst),
receipts in nhl_state.db under steps prefixed nhl_.
"""

import argparse
import json
import os
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

import zstandard

MART_ROOT = Path(__file__).resolve().parent
RAW = MART_ROOT / "data" / "raw_nhl"
STATE = MART_ROOT / "nhl_state.db"
UA = "Mozilla/5.0 (compatible; goat-hockey/0.1; personal research; nhl-direct/0.1)"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
from rawio import each_file as raw_each, lines as raw_lines, resolve as raw_resolve  # noqa: E402
PAUSE_S = float(os.environ.get("NHL_PAUSE_S", "1.2"))
API_WEB = "https://api-web.nhle.com/v1"
API_STATS = "https://api.nhle.com/stats/rest/en"


def state() -> sqlite3.Connection:
    con = sqlite3.connect(STATE)
    con.execute("""CREATE TABLE IF NOT EXISTS receipts (
        step TEXT, key TEXT, status TEXT, attempts INT DEFAULT 0, updated TEXT,
        PRIMARY KEY (step, key))""")
    return con


def mark(con, step, key, status):
    con.execute("""INSERT INTO receipts (step, key, status, attempts, updated) VALUES (?,?,?,?, datetime('now'))
                   ON CONFLICT (step, key) DO UPDATE SET status=excluded.status,
                   attempts=receipts.attempts+1, updated=excluded.updated""",
                (step, key, status, 1))
    con.commit()


def already(con, step, key) -> bool:
    r = con.execute("SELECT status FROM receipts WHERE step=? AND key=?",
                    (step, str(key))).fetchone()
    return bool(r and r[0] == "ok")


def get(url: str, attempts: int = 3) -> dict:
    for i in range(attempts):
        time.sleep(PAUSE_S)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001 — log and back off, league API has no doc'd codes
            code = getattr(e, "code", None)
            if code in (400, 401, 403, 404):   # terminal 4xx — no retry
                raise
            if i == attempts - 1:
                raise
            print(f"  retry {url.split('/v1')[-1][:60]}: {e}", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError("unreachable")


def append_rows(path: Path, rows, extra: dict | None = None):
    with open(path, "a") as f:
        for row in rows:
            f.write(json.dumps(dict(row, **(extra or {})), separators=(",", ":")) + "\n")


def archive(path: Path):
    """Compress to .zst then verify-then-delete the raw (same policy as
    nhl_pull.paged(); ops 2026-11-19 — raws had been duplicating ~2.7GB)."""
    zpath = path.with_suffix(".jsonl.zst")
    if not zpath.exists() and path.exists():
        blob = path.read_bytes()
        zpath.write_bytes(zstandard.ZstdCompressor(level=10).compress(blob))
    if zpath.exists() and path.exists():
        blob = path.read_bytes()
        if zstandard.ZstdDecompressor().decompress(zpath.read_bytes(), max_output_size=2 ** 32) == blob:
            path.unlink()


def season_game_ids(season: int) -> list:
    """Sweep the schedule date-by-date across the season's window."""
    # season 2025 = 2025-07-01 .. 2026-07-01 window; api-web schedule by date
    import datetime as dt
    out = []
    start = dt.date(season, 8, 1)
    end = dt.date(season + 1, 7, 15)
    d = start
    while d <= end:
        try:
            j = get(f"{API_WEB}/schedule/{d.isoformat()}")
        except urllib.error.HTTPError as e:
            if e.code == 400:      # off-season dates 400 instead of empty
                d += dt.timedelta(days=1)
                continue
            raise
        for day in j.get("gameWeek", []):
            if day.get("date") != d.isoformat():
                continue
            for g in day.get("games", []):
                # 2025<02>0001: chars 4-5 encode game type (01 pre, 02 reg, 03 playoffs)
                if str(g["id"])[4:6] not in ("02", "03"):
                    continue
                out.append({"nhl_id": g["id"], "date": g.get("gameDate", d.isoformat())[:10],
                            "away": g.get("awayTeam", {}).get("abbrev"),
                            "home": g.get("homeTeam", {}).get("abbrev")})
        d += dt.timedelta(days=1)
    return out


def current_season(today=None) -> int:
    """Start year of the season a date falls in: 2026 runs Jul 2026 - Jun 2027."""
    import datetime as dt
    d = today or dt.date.today()
    return d.year if d.month >= 7 else d.year - 1


def games_for_season(con, season: int) -> list:
    """Ids of the games to pull for a season. The season in progress reads its
    club schedule (season_games_<season>, rewritten by --club-schedule,
    finished games only); a swept season reads schedule_<season>. Either may be
    stored raw or as .zst only."""
    club = raw_resolve(RAW / f"season_games_{season}.pages.jsonl")
    if club:
        return sorted(json.loads(l)["nhl_id"] for l in raw_lines(club))
    path = raw_resolve(RAW / f"schedule_{season}.pages.jsonl")
    if path is None:
        raise SystemExit(f"schedule_{season} not swept yet (--schedule {season} or --club-schedule {season})")
    return sorted({json.loads(l)["nhl_id"] for l in raw_lines(path)})


def club_schedule(con, season: int) -> None:
    """The season's game list WITH SCORES, one request per club — the
    in-progress-season replacement for the date sweep, which needs ~350
    requests and returns ids but no scores. Regular season and playoffs only
    (gameType 2/3, the date sweep's id rule); finished = OFF/FINAL.

    Rewrites two files on every run:
      season_games_<season>  finished games only — the recap source and the
                             boxscore to-do list
      schedule_<season>      the standard id/date/teams rows
    """
    best = None
    for f in raw_each(RAW, "schedule_*.pages.jsonl"):   # every club has home games
        y = int(f.name.split("_")[1].split(".")[0])
        if y != season and (best is None or y > best[0]):
            best = (y, f)
    if best is None:
        raise SystemExit("no swept schedule on disk to take the club list from")
    clubs = sorted({json.loads(l)["home"] for l in raw_lines(best[1])})

    rows = {}
    for abbr in clubs:
        # season id is both years in full: 2026 -> 20262027
        j = get(f"{API_WEB}/club-schedule-season/{abbr}/{season}{season + 1}")
        for g in j.get("games") or []:
            if g.get("gameType") not in (2, 3):
                continue
            home, away = g.get("homeTeam") or {}, g.get("awayTeam") or {}
            rows[g["id"]] = {
                "nhl_id": g["id"], "date": (g.get("gameDate") or "")[:10],
                "home": home.get("abbrev"), "away": away.get("abbrev"),
                "hs": home.get("score"), "as": away.get("score"),
                "state": g.get("gameState"), "game_type": g.get("gameType"),
                "period": (g.get("periodDescriptor") or {}).get("number"),
            }
    games = sorted(rows.values(), key=lambda r: (r["date"], r["nhl_id"]))
    finished = [r for r in games if r["state"] in ("OFF", "FINAL")]
    if not finished:
        # an empty answer is an outage, not a season: keep the previous file
        raise SystemExit(f"club schedule {season}: no finished games returned")
    for name, out in ((f"season_games_{season}.pages.jsonl", finished),
                      (f"schedule_{season}.pages.jsonl",
                       [{k: r[k] for k in ("nhl_id", "date", "away", "home")} | {"season": season}
                        for r in games])):
        tmp = RAW / f"{name}.tmp"
        with open(tmp, "w") as f:
            for r in out:
                f.write(json.dumps(r, separators=(",", ":")) + "\n")
        tmp.replace(RAW / name)
    mark(con, "nhl_club_schedule", season, "ok")
    print(f"club schedule {season}: {len(games)} games, {len(finished)} finished, "
          f"through {finished[-1]['date']}", flush=True)


def pull_edge(con, seasons: list):
    """EDGE skater-detail per skater per season (api-web, open). Speeds,
    bursts, distance with league percentiles. Skater ids from the shifts
    mart (NHL id space). ~900 skaters × seasons at 1.2s pacing."""
    ids_path = RAW / "edge_skater_ids.json"
    if ids_path.exists():
        pids = json.loads(ids_path.read_text())
    else:
        # derive from the shifts mart (NHL id space)
        import pandas as pd
        mart = MART_ROOT.parent / "hockey_mart" / "data" / "mart" / "shifts.parquet"
        pids = sorted(int(v) for v in pd.read_parquet(mart)["pid"].dropna().unique())
        ids_path.write_text(json.dumps(pids))
    path = RAW / f"edge_skater_detail.pages.jsonl"
    done = 0
    for season in seasons:
        for pid in pids:
            key = f"{season}_{pid}"
            if already(con, "nhl_edge", key):
                continue
            try:
                j = get(f"{API_WEB}/edge/skater-detail/{pid}/{season}/2")
            except urllib.error.HTTPError as e:
                if e.code in (400, 404):    # skaters with no EDGE report
                    mark(con, "nhl_edge", key, "empty")
                    continue
                raise
            with open(path, "a") as f:
                f.write(json.dumps({"nhl_pid": pid, "season": season, **j},
                                   separators=(",", ":")) + "\n")
            mark(con, "nhl_edge", key, "ok" if j else "empty")
            done += 1
            if done % 50 == 0:
                print(f"edge: {done} pulled...", flush=True)
    print(f"edge: {done} skater-seasons pulled")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--schedule", type=int, metavar="SEASON")
    ap.add_argument("--plays", type=int, metavar="SEASON")
    ap.add_argument("--shifts", type=int, metavar="SEASON")
    ap.add_argument("--boxscores", type=int, metavar="SEASON",
                    help="gamecenter boxscore per game (free; replaces the "
                         "BDL box tier lost at trial cancel 2026-11-21)")
    ap.add_argument("--club-schedule", type=int, metavar="SEASON",
                    help="season in progress: game list with scores in one request per club")
    ap.add_argument("--pilot", action="store_true", help="schedule 2025 + 5 games of plays+shifts (§7)")
    ap.add_argument("--edge", nargs=1, metavar="SEASONPAIR",
                    help="EDGE skater-detail pull, e.g. --edge 20242025")
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    con = state()
    try:
        seasons = [2025] if args.pilot else [args.schedule or args.club_schedule or args.plays
                                       or args.shifts or args.boxscores]
        season = seasons[0]
        if args.schedule or args.pilot:
            path = RAW / f"schedule_{season}.pages.jsonl"
            if already(con, "nhl_schedule", season) and path.exists():
                print(f"schedule {season}: receipt ok, skip")
            else:
                games = season_game_ids(season)
                with open(path, "w") as f:
                    for g in games:
                        f.write(json.dumps(dict(g, season=season),
                                           separators=(",", ":")) + "\n")
                mark(con, "nhl_schedule", season, "ok" if games else "empty")
                print(f"schedule {season}: {len(games)} game ids")
        if args.club_schedule:
            club_schedule(con, season)
        if args.edge:
            pull_edge(con, args.edge)
        if args.plays or args.pilot:
            gids = games_for_season(con, season)
            sample = gids[:5] if args.pilot else gids
            path = RAW / f"nhl_plays_{season}.pages.jsonl"
            done = 0
            for gid in sample:
                key = f"{season}_{gid}"
                if already(con, "nhl_plays", key):
                    continue
                j = get(f"{API_WEB}/gamecenter/{gid}/play-by-play")
                append_rows(path, j.get("plays", []), {"nhl_id": gid})
                mark(con, "nhl_plays", key, "ok" if j.get("plays") else "empty")
                done += 1
                if done % 25 == 0:
                    print(f"nhl_plays {season}: {done}/{len(sample)}...", flush=True)
            if not args.pilot and done == len(sample):
                archive(path)
            print(f"nhl_plays {season}: {done} games")
        if args.boxscores:
            gids = games_for_season(con, season)
            path = RAW / f"boxscores_{season}.pages.jsonl"
            done = 0
            todo = [g for g in gids if not already(con, "nhl_boxscores", f"{season}_{g}")]
            for gid in todo:
                try:
                    j = get(f"{API_WEB}/gamecenter/{gid}/boxscore")
                except urllib.error.HTTPError as e:
                    if e.code == 404:        # not published yet: pull it next run
                        continue
                    raise
                append_rows(path, [j], {"nhl_id": gid})
                mark(con, "nhl_boxscores", f"{season}_{gid}", "ok")
                done += 1
                if done % 100 == 0:
                    print(f"boxscores {season}: {done}/{len(todo)}...", flush=True)
            # Archive a finished season once every game is on disk. The season
            # in progress keeps its raw file: it is appended to nightly, and an
            # archive is never rewritten, so archiving it would strand every
            # later game in a second file.
            if gids and season < current_season() and all(
                    already(con, "nhl_boxscores", f"{season}_{g}") for g in gids):
                archive(path)
            print(f"boxscores {season}: {done} new, {len(todo) - done} not pulled", flush=True)
        if args.shifts or args.pilot:
            gids = games_for_season(con, season)
            sample = gids[:5] if args.pilot else gids
            path = RAW / f"nhl_shiftcharts_{season}.pages.jsonl"
            done = 0
            for gid in sample:
                key = f"{season}_{gid}"
                if already(con, "nhl_shiftcharts", key):
                    continue
                try:
                    j = get(f"{API_STATS}/shiftcharts?cayenneExp=gameId={gid}")
                except urllib.error.HTTPError as e:
                    if e.code == 400:  # games without shift data reject, not empty
                        mark(con, "nhl_shiftcharts", key, "unsupported")
                        continue
                    raise
                rows = j.get("data", [])
                append_rows(path, rows, {"nhl_id": gid})
                mark(con, "nhl_shiftcharts", key, "ok" if rows else "empty")
                done += 1
                if done % 100 == 0:
                    print(f"nhl_shiftcharts {season}: {done}/{len(sample)}...", flush=True)
            if not args.pilot and done == len(sample):
                archive(path)
            print(f"nhl_shiftcharts {season}: {done} games")
    finally:
        con.close()


if __name__ == "__main__":
    main()
