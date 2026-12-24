"""NHL-direct pulls — the league's own open APIs, no key, no trial window.

    python nhl_direct.py --schedule 2025        # season -> NHL game ids (schedule sweep)
    python nhl_direct.py --plays 2025           # play-by-play per game (games from --schedule)
    python nhl_direct.py --shifts 2025          # SHIFTCHARTS per game (the RAPM unlock)
    python nhl_direct.py --club-schedule 2026  # in-progress season: games WITH scores (32 requests)
    python nhl_direct.py --boxscores 2026      # gamecenter boxscore per finished game
    python nhl_direct.py --edge                 # NHL EDGE: every tier not yet receipted (§18-§23 data)
    python nhl_direct.py --edge-tier 1          # one tier: 1 skater-detail, 2 goalie-detail, 3 team,
                                                # 4-7 skater speed / shot-speed / distance / shot-location
    python nhl_direct.py --edge-dry-run         # the plan and its request counts, no requests
    python nhl_direct.py --edge-refresh 2026    # re-pull the season in progress from scratch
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


# ---- NHL EDGE (api-web, open) -------------------------------------------------
# EDGE reports exist from 2021-22 on (seasonsWithEdgeStats), one per league id
# per season per game type (2 regular season, 3 playoffs). The universe is the
# box mart: one request per (NHL id, season, game type) pair that has a
# box-score row, so none is spent on a pair that cannot exist. Tiers are
# ordered so an endpoint completes for every season before the next starts:
# the reads registered in RESULTS-HOCKEY §18-§22 run on tiers 1-3.
EDGE_SEASON_FLOOR = 2021
EDGE_GAME_TYPES = (2, 3)
EDGE_TIERS = {                                     # tier: (file name, endpoint, universe)
    1: ("skater_detail", "skater-detail", "skater"),
    2: ("goalie_detail", "goalie-detail", "goalie"),
    3: ("team", None, "team"),
    4: ("skater_speed", "skater-skating-speed-detail", "skater"),
    5: ("skater_shotspeed", "skater-shot-speed-detail", "skater"),
    6: ("skater_distance", "skater-skating-distance-detail", "skater"),
    7: ("skater_shotloc", "skater-shot-location-detail", "skater"),
}
EDGE_TEAM_ENDPOINTS = {                            # short name -> endpoint (one tier-3 file)
    "speed": "team-skating-speed-detail",
    "distance": "team-skating-distance-detail",
    "shotspeed": "team-shot-speed-detail",
    "shotloc": "team-shot-location-detail",
    "zonetime": "team-zone-time-details",
}
EDGE_TEAM_IDS = range(1, 35)                       # league ids 1-32 + expansion headroom; unknown ids receipt empty


def receipted(con, step, key) -> bool:
    """True for a pair that has a final receipt — ok, or empty (no report)."""
    r = con.execute("SELECT status FROM receipts WHERE step=? AND key=?",
                    (step, str(key))).fetchone()
    return bool(r and r[0] in ("ok", "empty"))


def edge_universe() -> dict:
    """{(season, game type): {"skater": ids, "goalie": ids}} — every pair with a
    box-score row from 2021-22 on. Read once per run. The nightly refresh
    rewrites the box mart, so a torn read is retried before it is raised."""
    import pandas as pd
    path = MART_ROOT / "data" / "mart" / "box_player_game.parquet"
    for attempt in range(3):
        try:
            df = pd.read_parquet(path, columns=["nhl_pid", "season", "game_id", "is_goalie"])
            break
        except Exception:  # noqa: BLE001 — the parquet is mid-rewrite
            if attempt == 2:
                raise
            time.sleep(5)
    df = df[df["season"] >= EDGE_SEASON_FLOOR]
    df = df.assign(game_type=(df["game_id"] // 10000) % 100)   # 2025020001 -> 2 regular, 3 playoffs
    out = {}
    for (season, gt), rows in df.groupby(["season", "game_type"]):
        goalie = rows["is_goalie"].astype(bool).to_numpy()
        out[(int(season), int(gt))] = {
            "skater": sorted(int(v) for v in rows.loc[~goalie, "nhl_pid"].unique()),
            "goalie": sorted(int(v) for v in rows.loc[goalie, "nhl_pid"].unique()),
        }
    return out


def edge_groups(tier: int, universe: dict) -> list:
    """[(season, season id, game type, [(id, [(endpoint, url)])])] in pull order:
    the season in progress first (most perishable, and what the site shows),
    then newest completed to oldest; regular season before playoffs."""
    _, endpoint, kind = EDGE_TIERS[tier]
    cur = current_season()
    seasons = (range(EDGE_SEASON_FLOOR, cur + 1) if kind == "team"
               else (s for s, _ in universe))
    seasons = sorted(set(seasons), key=lambda s: (s != cur, -s))
    groups = []
    for season in seasons:
        sid = f"{season}{season + 1}"
        for gt in EDGE_GAME_TYPES:
            if (season, gt) not in universe:
                continue                      # no box-score rows: no playoff round yet
            ids = EDGE_TEAM_IDS if kind == "team" else universe[(season, gt)][kind]
            items = []
            for pid in ids:
                eps = (EDGE_TEAM_ENDPOINTS.items() if kind == "team" else ((endpoint, endpoint),))
                items.append((pid, [(short, f"{API_WEB}/edge/{e}/{pid}/{sid}/{gt}") for short, e in eps]))
            if items:
                groups.append((season, sid, gt, items))
    return groups


def edge_key(sid: str, gt: int, pid: int, endpoint: str | None = None) -> str:
    return f"{sid}_{gt}_{pid}" + (f"_{endpoint}" if endpoint else "")


def edge_file(name: str, sid: str, gt: int) -> Path:
    return RAW / f"edge_{name}_{sid}_{gt}.pages.jsonl"


def edge_refresh(con, season: int) -> None:
    """Drop the season in progress's EDGE receipts and files so it is pulled
    anew. A finished season is refused: it is static, its archive is never
    rewritten, and a second file for it would strand the first."""
    if season != current_season():
        raise SystemExit(f"--edge-refresh: {season} is not the season in progress ({current_season()})")
    sid = f"{season}{season + 1}"
    dropped = 0
    for name, _, _ in EDGE_TIERS.values():
        dropped += con.execute("DELETE FROM receipts WHERE step=? AND substr(key,1,8)=?",
                               (f"nhl_edge_{name}", sid)).rowcount
    con.commit()
    files = list(RAW.glob(f"edge_*_{sid}_*.pages.jsonl*"))
    for p in files:
        p.unlink()
    print(f"edge refresh {sid}: {dropped} receipts and {len(files)} file(s) dropped", flush=True)


def pull_edge(con, tiers: list, dry: bool = False, limit: int | None = None) -> bool:
    """Pull the given EDGE tiers in order. True once every pair has a receipt.

    One file per endpoint, season and game type (edge_<tier>_<season><season+1>_<gt>
    .pages.jsonl; rows = the response under nhl_pid|team_id, season, game_type).
    A finished season is archived — verify-then-delete — when every pair in its
    file is receipted; the season in progress keeps its raw file because its
    universe grows. dry prints the plan only. limit stops after that many
    requests (a test run: nothing fails, the next run continues from receipts).
    """
    universe = edge_universe()
    made = 0
    complete = True
    for tier in tiers:
        name, _, kind = EDGE_TIERS[tier]
        step = f"nhl_edge_{name}"
        groups = edge_groups(tier, universe)
        pulled = 0
        for season, sid, gt, items in groups:
            path = edge_file(name, sid, gt)
            todo = [(pid, short, url) for pid, urls in items for short, url in urls
                    if not receipted(con, step, edge_key(sid, gt, pid, short if kind == "team" else None))]
            if dry:
                if todo:
                    print(f"  {sid} gt{gt}: {len(todo)} to pull, {len(items)} pairs", flush=True)
                continue
            for pid, short, url in todo:
                if limit is not None and made >= limit:
                    print(f"edge: --edge-limit {limit} reached ({made} requests)", flush=True)
                    return False
                key = edge_key(sid, gt, pid, short if kind == "team" else None)
                try:
                    j = get(url)
                except urllib.error.HTTPError as e:
                    if e.code in (400, 404):        # no EDGE report for this pair
                        mark(con, step, key, "empty")
                        made += 1
                        continue
                    raise
                row = dict(j, **({"team_id": pid, "endpoint": EDGE_TEAM_ENDPOINTS[short]}
                                  if kind == "team" else {"nhl_pid": pid}),
                           season=sid, game_type=gt)
                append_rows(path, [row])
                mark(con, step, key, "ok" if j else "empty")
                made += 1
                pulled += 1
                if pulled % 200 == 0:
                    print(f"edge tier {tier} {name} {sid} gt{gt}: {pulled} pulled...", flush=True)
            # A finished season's file is complete: archive it. The season in
            # progress is appended to on later runs and an archive is never
            # rewritten, so archiving it would strand every later row.
            if (season < current_season() and items and all(
                    receipted(con, step, edge_key(sid, gt, pid, short if kind == "team" else None))
                    for pid, urls in items for short, _ in urls)):
                archive(path)
        left = sum(1 for season, sid, gt, items in groups for pid, urls in items for short, _ in urls
                   if not receipted(con, step, edge_key(sid, gt, pid, short if kind == "team" else None)))
        complete &= left == 0
        total = sum(len(items) * len(items[0][1]) for _, _, _, items in groups)
        print(f"edge tier {tier} {name}: {pulled} pulled, {total - left} of {total} requests receipted, "
              f"{left} left", flush=True)
        if dry and left:
            print(f"  {left} requests, about {left * PAUSE_S / 3600:.1f} h at {PAUSE_S}s pacing", flush=True)
    return complete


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
    ap.add_argument("--edge", action="store_true",
                    help="pull every NHL EDGE tier that is not yet receipted (tiers 1-7, in order)")
    ap.add_argument("--edge-tier", type=int, metavar="N",
                    help="one EDGE tier only: 1 skater-detail, 2 goalie-detail, 3 team, "
                         "4 skating-speed, 5 shot-speed, 6 skating-distance, 7 shot-location detail")
    ap.add_argument("--edge-dry-run", action="store_true",
                    help="print the EDGE plan and its request counts; make no requests")
    ap.add_argument("--edge-refresh", type=int, metavar="SEASON",
                    help="drop the season in progress's EDGE receipts and files so it is pulled again")
    ap.add_argument("--edge-limit", type=int, metavar="N",
                    help="stop after N requests (test runs); nothing fails, the next run continues")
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
        if args.edge or args.edge_tier or args.edge_dry_run or args.edge_refresh:
            if args.edge_refresh:
                edge_refresh(con, args.edge_refresh)
            tiers = [args.edge_tier] if args.edge_tier else list(EDGE_TIERS)
            done = pull_edge(con, tiers, dry=args.edge_dry_run, limit=args.edge_limit)
            if not done and not (args.edge_dry_run or args.edge_limit):
                raise SystemExit("EDGE pull incomplete — receipts hold, re-run to continue")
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
