"""balldontlie NHL pulls — the GOAT hockey data spine.

    python nhl_pull.py --probe                  # rate-limit burst + floor/detail probes (cheap)
    python nhl_pull.py --backfill               # games 1988-2026, registry, periods, box scores
    python nhl_pull.py --games 2015 --games 2025
    python nhl_pull.py --games-all 1988 2026    # every season in the range
    python nhl_pull.py --box 2015               # box scores (2005+, season= param)
    python nhl_pull.py --plays 2015             # play-by-play, 1 req/game, needs games_<season>
    python nhl_pull.py --periods 2015           # team+player period stats (2010+)
    python nhl_pull.py --registry               # teams, players, standings (current)
    python nhl_pull.py --convert                # data/raw/*.pages.jsonl(.zst) -> data/parquet/

The key is account-wide: read from .env beside this file if present, else
../hoops_mart/.env (NBA_BDL_KEY — legacy name, never committed). Pacing: the
owner's BDL rule (2026-10-29) is PAUSE_S=13 (5 req/min) during trial windows
even when the tier allows more; that stays the default until the owner says
otherwise. `--probe` measures where the ceiling actually is. 401 on a premium
endpoint is a TIER verdict, not retried; 429 backs off and retries; network
down trips a process-wide breaker and the step re-runs later for free because
every page is receipt- and checkpoint-deduped.

Probed facts (2026-11-15, see KB goat-hockey-data-plan-and-bdl-harvest.md):
games 1988+; box_scores 2005+; plays 2010+ (2005 empty) with xCoord/yCoord/
zoneCode/shotType/situation; team/player_period_stats 2010+ on this tier.
Array params MUST use seasons[]= syntax (seasons= returns HTTP 400). plays
`order` is not stable — sort by period+time downstream, never array position.
Box scores/season data rebuild per-player season stats locally; there is no
bulk per-player season endpoint worth its request cost (~17K for 17 seasons).
"""

import argparse
import http.client
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd
import zstandard

MART_ROOT = Path(__file__).resolve().parent
RAW = MART_ROOT / "data" / "raw"
PARQUET = MART_ROOT / "data" / "parquet"
STATE = MART_ROOT / "nhl_state.db"
UA = "Mozilla/5.0 (compatible; hockey-mart/0.1; personal analytics)"
API = "https://api.balldontlie.io/nhl/v1"


def load_key() -> str:
    local = MART_ROOT / ".env"
    src = next((p for p in (local,
                            Path.home() / "Projects" / "vt_baseball" / "hoops_mart" / ".env")
                if p.exists()), None)
    if src is None:
        raise SystemExit("no NBA_BDL_KEY found (hockey_mart/.env or hoops_mart/.env)")
    for line in src.read_text().splitlines():
        if line.startswith("NBA_BDL_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit(f"no NBA_BDL_KEY in {src}")


KEY = load_key()
PAUSE_S = float(os.environ.get("BDL_PAUSE_S", "13"))  # owner rule: 5 req/min trial pacing
PER_PAGE = 100  # spec max
MAX_ATTEMPTS = 4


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


class TierError(RuntimeError):
    """401 — endpoint exists but this key's tier does not carry it."""


class NetworkDown(RuntimeError):
    """Connection-level failure. Never marks work err — re-run resumes free."""


_NET_DOWN = [False]


def get(url: str) -> dict:
    if _NET_DOWN[0]:
        raise NetworkDown(f"network down (breaker): {url}")
    time.sleep(PAUSE_S)
    req = urllib.request.Request(url, headers={"Authorization": KEY, "User-Agent": UA,
                                               "Accept": "application/json"})
    conn_deadline = time.monotonic() + 180
    http_attempts = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
            _NET_DOWN[0] = False
            return json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise TierError(f"tier does not include {url.split('/v1/')[-1].split('?')[0]}")
            http_attempts += 1
            if e.code not in (429, 500, 502, 503) or http_attempts >= MAX_ATTEMPTS:
                raise RuntimeError(f"{url}: HTTP {e.code}")
            time.sleep(min(2 ** http_attempts * 5, 60))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, http.client.IncompleteRead) as e:
            if time.monotonic() >= conn_deadline:
                _NET_DOWN[0] = True
                raise NetworkDown(f"connection down: {url}: {type(e).__name__} {e}")


def qs(params: dict) -> str:
    """Query string with [] kept readable: seasons[]=2025 (BDL requires the
    bracket form for arrays; bare seasons= is a 400)."""
    parts = []
    for k, v in params.items():
        if isinstance(v, bool):
            v = "true" if v else "false"
        if isinstance(v, list):
            parts.append(f"{urllib.parse.quote(k)}=" + "&".join(f"{urllib.parse.quote(str(x))}" for x in v))
        else:
            parts.append(f"{urllib.parse.quote(k)}={urllib.parse.quote(str(v))}")
    return "&".join(parts)


def paged(con, step: str, name: str, endpoint: str, params: dict) -> int:
    """Cursor-paginated pull into data/raw/<name>.pages.jsonl, checkpointed
    per page. Archive to .jsonl.zst + receipt ok on the final page."""
    path = RAW / f"{name}.pages.jsonl"
    zpath = RAW / f"{name}.pages.jsonl.zst"
    if already(con, step, name) and (zpath.exists() or path.exists()):
        print(f"{name}: receipt ok, skip")
        return 0
    n = 0
    cursor = None
    sidecar = RAW / f"{name}.cursor"
    if path.exists() and sidecar.exists():
        cursor = sidecar.read_text().strip() or None
        with open(path) as f:
            n = sum(1 for _ in f)
        print(f"{name}: resuming from {n} rows at cursor {cursor}")
    elif path.exists():  # no cursor sidecar -> row set is untrusted, restart clean
        path.unlink()
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    while True:
        p = dict(params, per_page=PER_PAGE)
        if cursor:
            p["cursor"] = cursor
        j = get(f"{API}/{endpoint}?{qs(p)}")
        rows = j.get("data", [])
        with open(path, "a") as f:
            for row in rows:
                f.write(json.dumps(row, separators=(",", ":")) + "\n")
        n += len(rows)
        meta = j.get("meta") or {}
        cursor = meta.get("next_cursor")
        sidecar.write_text(str(cursor or ""))
        if not rows or not cursor:
            break
        if n % 1000 < PER_PAGE:
            print(f"{name}: {n} rows...", flush=True)
    if n == 0:
        mark(con, step, name, "empty")
        print(f"{name}: EMPTY")
        return 0
    if not zpath.exists():
        with open(path, "rb") as f, open(zpath, "wb") as out:
            blob = f.read()
            out.write(zstandard.ZstdCompressor(level=10).compress(blob))
        # verify-then-delete the raw (repo storage policy: zst-only once complete)
        with open(zpath, "rb") as f:
            if zstandard.ZstdDecompressor().decompress(f.read(), max_output_size=2**32) == blob:
                path.unlink()
    mark(con, step, name, "ok")
    print(f"{name}: {n} rows, archived")
    return n


def convert(name: str, flat=None):
    """One jsonl(.zst) file -> parquet. `flat` optionally json_normalizes
    nested dicts (box_scores player/game, plays details)."""
    zpath = RAW / f"{name}.pages.jsonl.zst"
    path = zpath.with_suffix("") if zpath.exists() else RAW / f"{name}.pages.jsonl"
    if not (zpath.exists() or path.exists()):
        return False
    opener = zstandard.ZstdDecompressor().stream_reader if zpath.exists() else open
    rows = []
    with (zstandard.ZstdDecompressor().stream_reader(open(zpath, "rb")) if zpath.exists()
          else open(path)) as f:
        for line in f:
            rows.append(json.loads(line))
    df = pd.json_normalize(rows) if flat else pd.DataFrame(rows)
    out = PARQUET / f"{name}.parquet"
    df.to_parquet(out, compression="zstd")
    print(f"{out.name}: {len(df)} rows, {out.stat().st_size/1e6:.1f} MB")
    return True


# ---------- pulls ----------

def pull_games(con, season: int):
    return paged(con, "games", f"games_{season}", "games", {"seasons[]": [season]})


def pull_box(con, season: int):
    return paged(con, "box", f"box_{season}", "box_scores", {"season": season})


def pull_team_periods(con, season: int):
    return paged(con, "team_periods", f"team_periods_{season}", "team_period_stats", {"season": season})


def pull_player_periods(con, season: int):
    return paged(con, "player_periods", f"player_periods_{season}", "player_period_stats", {"season": season})


def pull_plays(con, season: int):
    """One request per game. Game ids come from the games_<season> parquet
    (or jsonl if not yet converted). Plays pull is the multi-day one."""
    pq = PARQUET / f"games_{season}.parquet"
    if pq.exists():
        gids = pd.read_parquet(pq, columns=["id"])["id"].tolist()
    else:
        path = RAW / f"games_{season}.pages.jsonl"
        if not path.exists():
            raise SystemExit(f"games_{season} not pulled yet (--games {season} first)")
        gids = [json.loads(l)["id"] for l in open(path)]
    done = 0
    for gid in gids:
        key = f"{season}_{gid}"
        if already(con, "plays", key):
            continue
        j = get(f"{API}/plays?game_id={gid}")
        rows = j.get("data", [])
        path = RAW / f"plays_{season}.pages.jsonl"
        with open(path, "a") as f:
            for row in rows:
                f.write(json.dumps(dict(row, game_id=gid), separators=(",", ":")) + "\n")
        mark(con, "plays", key, "ok" if rows else "empty")
        done += 1
        if done % 100 == 0:
            print(f"plays_{season}: {done}/{len(gids)} games...", flush=True)
    print(f"plays_{season}: {done} new games pulled")


def game_ids_for(con, season: int) -> list:
    pq = PARQUET / f"games_{season}.parquet"
    if pq.exists():
        return pd.read_parquet(pq, columns=["id"])["id"].tolist()
    path = RAW / f"games_{season}.pages.jsonl"
    if not path.exists():
        raise SystemExit(f"games_{season} not pulled yet (--games {season} first)")
    return [json.loads(l)["id"] for l in open(path)]


def pull_lineups(con, season: int):
    """Trial-gated (GOAT). Pre-game projected lineups; past seasons may be
    empty — receipt 'empty' settles that permanently."""
    return paged(con, "lineups", f"trial_lineups_{season}", "projected_lineups", {"season": season})


def pull_odds_opening(con, season: int, batch: int = 25):
    """Trial-gated (GOAT). Requires game_ids[] or dates — batched per request.
    Only the last completed + ongoing seasons exist; 2025+2026 is everything."""
    gids = game_ids_for(con, season)
    n = 0
    for i in range(0, len(gids), batch):
        chunk = gids[i:i + batch]
        name = f"odds_opening_{season}_b{i // batch:04d}"
        n += paged(con, "odds_opening", name, "odds/opening", {"game_ids[]": chunk})
    print(f"odds_opening_{season}: {len(gids)} games in {(len(gids) + batch - 1) // batch} batches")


def pull_props_opening(con, season: int):
    """Trial-gated (GOAT). One request per game, single response each."""
    gids = game_ids_for(con, season)
    done = 0
    path = RAW / f"props_opening_{season}.pages.jsonl"
    for gid in gids:
        key = f"{season}_{gid}"
        if already(con, "props_opening", key):
            continue
        j = get(f"{API}/odds/player_props/opening?game_id={gid}")
        rows = j.get("data", j if isinstance(j, list) else [])
        with open(path, "a") as f:
            for row in rows:
                f.write(json.dumps(dict(row, game_id=gid), separators=(",", ":")) + "\n")
        mark(con, "props_opening", key, "ok" if rows else "empty")
        done += 1
        if done % 100 == 0:
            print(f"props_opening_{season}: {done}/{len(gids)} games...", flush=True)
    print(f"props_opening_{season}: {done} new games pulled")


PLAYER_LEADER_TYPES = ("points", "goals", "assists", "plus_minus", "penalty_minutes",
                        "power_play_goals", "game_winning_goals", "shots_on_goal",
                        "faceoff_winning_pctg", "time_on_ice_per_game", "wins",
                        "goals_against_average", "save_pctg", "shutouts")
TEAM_LEADER_TYPES = ("points", "goals_per_game", "goals_against_per_game",
                     "power_play_percentage", "penalty_kill_percentage",
                     "faceoff_win_percentage", "shots_on_goal_per_game")


def pull_snapshot(con, endpoint: str, params: dict):
    """Single-response endpoint (no pagination) -> one jsonl file."""
    path = RAW / f"{endpoint.replace('/', '_')}.pages.jsonl"
    j = get(f"{API}/{endpoint}?{qs(params)}" if params else f"{API}/{endpoint}")
    rows = j.get("data", [])
    with open(path, "w") as f:  # current-state feed: overwrite, not append
        for row in rows:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
    print(f"{endpoint}: {len(rows)} rows (snapshot)")


def pull_odds_window(con, dates: list):
    """Current odds for upcoming dates, batched per date (game_ids not known
    pre-schedule pull; the odds endpoint accepts dates=)."""
    for d in dates:
        name = f"odds_current_{d}"
        if already(con, "odds_current", name):
            continue
        j = get(f"{API}/odds?dates[]={d}&per_page={PER_PAGE}")
        rows = j.get("data", [])
        path = RAW / f"{name}.pages.jsonl"
        with open(path, "a") as f:
            for row in rows:
                f.write(json.dumps(dict(row, date=d), separators=(",", ":")) + "\n")
        mark(con, "odds_current", name, "ok" if rows else "empty")
        print(f"odds {d}: {len(rows)} rows")


def pull_leaders(con, seasons=(2025, 2026)):
    """Stat leaders per type — a handful of requests, no pagination expected.
    Unknown type -> HTTP 400/404 -> receipt 'unsupported', never retried."""
    import http.client
    done = 0
    path = RAW / "leaders.pages.jsonl"
    with open(path, "a") as f:
        for season in seasons:
            for scope, types in (("player", PLAYER_LEADER_TYPES), ("team", TEAM_LEADER_TYPES)):
                for t in types:
                    key = f"{season}_{scope}_{t}"
                    if already(con, "leaders", key):
                        continue
                    try:
                        j = get(f"{API}/{scope}_stats/leaders?season={season}&type={t}")
                        rows = j.get("data", [])
                    except (RuntimeError, TierError) as e:
                        mark(con, "leaders", key, "unsupported")
                        print(f"leaders {season} {scope}/{t}: unsupported ({str(e)[:60]})")
                        continue
                    for row in rows:
                        f.write(json.dumps(dict(row, season=season, scope=scope,
                                                type=t), separators=(",", ":")) + "\n")
                    mark(con, "leaders", key, "ok" if rows else "empty")
                    done += 1
                    if done % 10 == 0:
                        print(f"leaders: {done} types pulled...", flush=True)
    print(f"leaders: {done} new type-pulls written")


def pull_registry(con):
    paged(con, "registry", "teams", "teams", {})
    season = pd.Timestamp.now().year  # in-progress season (2026-27 => 2026)
    paged(con, "registry", f"standings_{season}", "standings", {"season": season})
    paged(con, "registry", "players_current", "players", {"seasons[]": [season]})


# ---------- probe ----------

def probe():
    """Cheap fact-finding. Safe on any tier: 429s are measured, not fought."""
    import time as t

    # 1) rate-limit burst: 30 requests, count 429s, measure elapsed
    print("== burst probe: 30 requests, no pause ==")
    codes = {}
    t0 = t.monotonic()
    for i in range(30):
        try:
            r = urllib.request.Request(f"{API}/teams?per_page=1",
                                       headers={"Authorization": KEY, "User-Agent": UA})
            with urllib.request.urlopen(r, timeout=30) as resp:
                codes[resp.status] = codes.get(resp.status, 0) + 1
        except urllib.error.HTTPError as e:
            codes[e.code] = codes.get(e.code, 0) + 1
        except Exception as e:
            codes[type(e).__name__] = codes.get(type(e).__name__, 0) + 1
    dt = t.monotonic() - t0
    print(f"   codes: {codes} in {dt:.1f}s -> sustained rate if zero 429s: {30/dt*60:.0f}/min")

    # 2) plays floor: first game of each season 2006-2009
    print("== plays floor probe ==")
    for season in (2006, 2007, 2008, 2009):
        j = get(f"{API}/games?{qs({'seasons[]': [season], 'per_page': 1})}")
        rows = j.get("data", [])
        if not rows:
            print(f"   {season}: no games")
            continue
        gid = rows[0]["id"]
        j2 = get(f"{API}/plays?game_id={gid}")
        n = len(j2.get("data", []))
        print(f"   {season}: game {gid} -> {n} plays")

    # 3) goal detail: does a goal play carry scorer/assist ids?
    print("== goal detail probe ==")
    j = get(f"{API}/games?{qs({'seasons[]': [2025], 'per_page': 5})}")
    gid = j["data"][0]["id"]
    pj = get(f"{API}/plays?game_id={gid}")
    goal = next((p for p in pj.get("data", []) if p.get("type") == "goal"), None)
    print(f"   goal play details: {json.dumps(goal.get('details'), default=str)[:400] if goal else 'none found'}")

    # 4) postseason coverage
    print("== postseason probe ==")
    j = get(f"{API}/games?{qs({'seasons[]': [2024], 'postseason': True, 'per_page': 1})}")
    rows = j.get("data", [])
    print(f"   2024 postseason games: {rows[0]['game_date'] if rows else 'EMPTY'}")


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--backfill", action="store_true",
                    help="games 1988-2026 + registry + periods 2010-2026 + box 2005-2026 (no plays)")
    ap.add_argument("--games", type=int, action="append")
    ap.add_argument("--games-all", nargs=2, type=int, metavar=("FROM", "TO"))
    ap.add_argument("--box", type=int, action="append")
    ap.add_argument("--plays", type=int, action="append")
    ap.add_argument("--periods", type=int, action="append",
                    help="team_period_stats (cheap; 2010+)")
    ap.add_argument("--periods-all", nargs=2, type=int, metavar=("FROM", "TO"))
    ap.add_argument("--box-all", nargs=2, type=int, metavar=("FROM", "TO"))
    ap.add_argument("--plays-all", nargs=2, type=int, metavar=("FROM", "TO"))
    ap.add_argument("--trial-snapshot", action="store_true",
                    help="trial-gated bundle: projected lineups + opening odds "
                         "(2025+2026) + 2026 opening player props")
    ap.add_argument("--props-opening", type=int, metavar="SEASON")
    ap.add_argument("--injuries", action="store_true",
                    help="current injury feed (1 request, no pagination)")
    ap.add_argument("--odds-current", action="store_true",
                    help="current odds for the next 7 days (trial-window data)")
    ap.add_argument("--leaders", action="store_true",
                    help="player/team stat leaders 2025+2026 (cheap)")
    ap.add_argument("--player-periods", type=int, action="append",
                    help="player_period_stats — EXPENSIVE: ~1.6K req/season and "
                         "redundant with plays timestamps; not in backfill")
    ap.add_argument("--registry", action="store_true")
    ap.add_argument("--archive-all", action="store_true",
                    help="verify-then-delete sweep over raw dirs (zstd level 10): "
                         "compress any raw lacking a zst, delete raws with identical "
                         "zst twins. Catches writers that bypass paged().")
    ap.add_argument("--convert", action="store_true")
    args = ap.parse_args()

    if args.probe:
        probe()
        return

    con = state()
    try:
        if args.convert:
            for season in range(1988, 2027):
                convert(f"games_{season}")
            for season in range(2005, 2027):
                convert(f"box_{season}", flat=True)
            for season in range(2010, 2027):
                convert(f"team_periods_{season}")
                convert(f"player_periods_{season}", flat=True)
            for season in range(2010, 2027):
                convert(f"plays_{season}", flat=True)
            for season in (2025, 2026):
                convert(f"trial_lineups_{season}", flat=True)
                for bz in sorted(RAW.glob(f"odds_opening_{season}_b*.pages.jsonl*")):
                    convert(bz.name.replace(".pages.jsonl.zst", "").replace(".pages.jsonl", ""), flat=True)
                convert(f"props_opening_{season}", flat=True)
            convert("teams")
            return

        if args.games_all:
            lo, hi = args.games_all
            for season in range(lo, hi + 1):
                pull_games(con, season)
        for season in args.games or []:
            pull_games(con, season)
        if args.registry:
            pull_registry(con)
        for season in args.periods or []:
            pull_team_periods(con, season)
        if args.periods_all:
            for season in range(args.periods_all[0], args.periods_all[1] + 1):
                pull_team_periods(con, season)
        if args.box_all:
            for season in range(args.box_all[0], args.box_all[1] + 1):
                pull_box(con, season)
        if args.plays_all:
            for season in range(args.plays_all[0], args.plays_all[1] + 1):
                pull_plays(con, season)
        if args.trial_snapshot:
            for season in (2026, 2025):
                pull_lineups(con, season)
                pull_odds_opening(con, season)
            pull_props_opening(con, 2026)
        if args.injuries:
            pull_snapshot(con, "player_injuries", {})
        if args.odds_current:
            import datetime as dt
            today = dt.date.today()
            pull_odds_window(con, [(today + dt.timedelta(days=i)).isoformat()
                                   for i in range(8)])
        if args.leaders:
            pull_leaders(con)
        if args.props_opening:
            pull_props_opening(con, args.props_opening)
        for season in args.player_periods or []:
            pull_player_periods(con, season)
        for season in args.box or []:
            pull_box(con, season)
        for season in args.plays or []:
            pull_plays(con, season)
        if args.archive_all:
            import zstandard
            raw_nhl = MART_ROOT / "data" / "raw_nhl"
            freed = 0
            import time as _t
            for d in (RAW, raw_nhl):
                for raw in sorted(Path(d).glob("*.jsonl")):
                    if _t.time() - raw.stat().st_mtime < 600:
                        print(f"archive-all: skip in-flight {raw.name}")
                        continue
                    z = raw.with_suffix(".jsonl.zst")
                    blob = raw.read_bytes()
                    if not z.exists():
                        z.write_bytes(zstandard.ZstdCompressor(level=10).compress(blob))
                    if zstandard.ZstdDecompressor().decompress(
                            z.read_bytes(), max_output_size=2 ** 32) == blob:
                        freed += len(blob)
                        raw.unlink()
                    else:
                        print(f"archive-all: MISMATCH kept {raw.name}")
            print(f"archive-all: freed {freed / 1e6:.1f} MB")
        if args.backfill:
            pull_games_all_default = range(1988, 2027)
            for season in pull_games_all_default:
                pull_games(con, season)
            pull_registry(con)
            for season in range(2010, 2027):
                pull_team_periods(con, season)
            for season in range(2005, 2027):
                pull_box(con, season)
            print("\nbackfill complete (no plays). Convert: --convert")
    finally:
        con.close()


if __name__ == "__main__":
    main()
