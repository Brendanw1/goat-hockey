"""The data date on every document the site reads (plan, step 3; dictionary hazard 20).

    python pipeline/docstamp.py                 # check every top-level document; exit 1 on a failure
    python pipeline/docstamp.py --stamp         # stamp the documents no nightly builder writes
    python pipeline/docstamp.py --web <dir>     # the same check on a copy of the export folder

A document says which games it covers, in five keys written by stamp():

    through       the date of the last game it covers, or null
    status        live: the season in progress; final: a completed season; closed: a source that
                  ended; none: a document with no data date of its own (the ledger), null through
    season_start  the first year of the season, or null for more than one season
    caveat        what a visitor should know; every page prints it. On a live document it is the
                  warning the check asks for, so builders keep plain description out of it there
    built_at      when the file was written (UTC)

A builder that cannot know its last game writes null with a caveat, never silence.

check() refuses, naming the document:
  - a document without the stamp;
  - a null through without a caveat;
  - a live document more than three days behind the league's last finished game, without a
    caveat. The reference is the league's own list of finished games, not today, so a holiday
    break is not staleness. With no finished game of the season yet, the rule does not apply;
  - a final document with neither a season nor a caveat;
  - a date after the league's last finished game.
It runs in the nightly before the publish gate and at the top of r2_sync.py, so a manual sync
cannot publish a silent or a stale bake either.

The per-game shot files are not stamped one by one: shots_index.json lists every game with its
date and is their record. Everything else at the top of data/export/web is a document.
"""

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
MART = ROOT / "hockey_mart" / "data" / "mart"
RAW_NHL = ROOT / "hockey_mart" / "data" / "raw_nhl"
RAW = ROOT / "hockey_mart" / "data" / "raw"
SEASON_FIX = ROOT / "staged" / "2026-12-season-fix" / "data"
OLDER_PBP = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "hockey_mart"))
from rawio import each_file as raw_each, lines as raw_lines, resolve as raw_resolve  # noqa: E402
from nhl_direct import current_season  # noqa: E402 — one definition of "the season in progress"

STATUSES = ("live", "final", "closed", "none")
KEYS = ("through", "status", "built_at")
STAMP_KEYS = KEYS + ("season_start", "caveat")
STALE_DAYS = 3
NO_GAMES = "No game of this season is finished yet."
UNREAD = "No page reads this document."
ODDS_CAVEAT = ("The licensed feed that provided the odds ended on 21 Nov 2026. The test failed "
               "on coverage, and the study is kept for the record.")
# The documents whose builders do not run in the nightly (see static_stamps)
STATIC = ("linemates.json", "lines_xg.json", "rapm.json", "rapm_diag.json", "gar.json",
          "clusters.json", "calibration.json", "toi_projection.json", "fingerprints.json",
          "odds.json", "shots.json", "shots_index.json")


def iso(v) -> str | None:
    """'2026-12-28', a pandas Timestamp or a numpy date -> 'YYYY-MM-DD'. Anything else -> None.
    The one thing it never returns is 'NaT'."""
    if v is None:
        return None
    try:
        return date.fromisoformat(str(v)[:10]).isoformat()
    except ValueError:
        return None


def day_word(iso_date: str) -> str:
    """'2025-10-07' -> '7 Oct 2025'."""
    d = date.fromisoformat(iso_date)
    return f"{d.day} {d.strftime('%b')} {d.year}"


def stamp(through, status: str, season_start: int | None = None, caveat: str | None = None) -> dict:
    """The five keys. Merge into a document where it is written:
    doc = {..., **stamp(through, "live", season)}."""
    if status not in STATUSES:
        raise ValueError(f"status {status!r} is not one of {STATUSES}")
    if status == "final" and season_start is None and not caveat:
        raise ValueError("a final document names its season_start or says in a caveat what it covers")
    if status == "none" and through is not None:
        raise ValueError("a document with no data date writes through: null")
    through = iso(through)
    if status == "live" and through is None and not caveat:
        caveat = NO_GAMES
    return {"through": through, "status": status, "season_start": season_start,
            "caveat": caveat or None,
            "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def game_dates(season: int) -> dict[int, str]:
    """League game id -> date for one season, from the league's club schedule: every game on it,
    played or not, playoffs included. Most mart tables carry only a game id."""
    f = raw_resolve(RAW_NHL / f"schedule_{season}.pages.jsonl")
    if f is None:
        return {}
    out = {}
    for line in raw_lines(f):
        r = json.loads(line)
        out[int(r["nhl_id"])] = iso(r["date"])
    return out


def last_date(game_ids, season: int) -> tuple[str | None, int, int]:
    """(the last date among these game ids, how many have a date, how many there are)."""
    ids = sorted({int(x) for x in game_ids if x == x})
    dates = game_dates(season)
    found = [dates[g] for g in ids if dates.get(g)]
    return (max(found) if found else None), len(found), len(ids)


def season_end(season: int, postseason: bool = False) -> str | None:
    """The last game date of a season in team_game.parquet."""
    import pandas as pd
    tg = pd.read_parquet(MART / "team_game.parquet", columns=["season", "postseason", "game_date"])
    d = tg[(tg["season"] == season) & (tg["postseason"] == postseason)]
    return iso(d["game_date"].max()) if len(d) else None


def league_through(season: int) -> str | None:
    """The date of the last finished game on the league's own list for the season."""
    f = raw_resolve(RAW_NHL / f"season_games_{season}.pages.jsonl")
    if f is None:
        return None
    dates = [d for d in (iso(json.loads(line)["date"]) for line in raw_lines(f)) if d]
    return max(dates) if dates else None


def check(web: Path = WEB, season: int | None = None) -> list[str]:
    """Every reason the folder must not be published. An empty list means every document says
    what it covers and nothing for the season in progress is quietly stale."""
    web = Path(web)
    season = current_season() if season is None else int(season)
    league = iso(league_through(season))
    fails = []
    for f in sorted(web.glob("*.json")):
        name = f.name
        try:
            doc = json.loads(f.read_text())
        except (OSError, ValueError) as e:
            fails.append(f"{name}: not a readable document ({e})")
            continue
        if not isinstance(doc, dict):
            fails.append(f"{name}: not an object")
            continue
        missing = [k for k in KEYS if k not in doc]
        if missing:
            fails.append(f"{name}: no {', '.join(missing)}")
            continue
        through, status = doc["through"], doc["status"]
        caveat = (doc.get("caveat") or "").strip()
        if status not in STATUSES:
            fails.append(f"{name}: status {status!r} is not one of {', '.join(STATUSES)}")
        if status == "none" and through is not None:
            fails.append(f"{name}: status none, yet through {through!r}")
        if through is None and not caveat:
            fails.append(f"{name}: through is null and no caveat says why")
        if status == "final" and doc.get("season_start") is None and not caveat:
            fails.append(f"{name}: final, with neither a season_start nor a caveat")
        if through is None:
            continue
        t = iso(through)
        if t is None:
            fails.append(f"{name}: through {through!r} is not a date")
        elif league and t > league:
            fails.append(f"{name}: through {t} is after the league's last finished game, {league}")
        elif status == "live" and league:
            behind = (date.fromisoformat(league) - date.fromisoformat(t)).days
            if behind > STALE_DAYS and not caveat:
                fails.append(f"{name}: live, but through {t} is {behind} days behind the league's "
                             f"last finished game ({league}) and no caveat says so")
    return fails


# ---- the documents whose builders do not run in the nightly ---------------------------
# Each entry reads its last game from its builder's own inputs. Nothing here is a typed date.
# The pass stamps a document once and leaves a stamp alone: a rebuilt document goes through
# stamp() in its builder, and the check refuses it until it does.

def _mtime(f: Path) -> str:
    return datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")


def _ids(parquet: Path, column: str, seasons=None, regular_only=False) -> list:
    """The game ids a table holds, for the given seasons. A table with no season column has
    league game ids, whose first four digits are the season."""
    import pandas as pd
    d = pd.read_parquet(parquet)
    x = d[column].dropna().astype("int64")
    if seasons is not None:
        x = x[d["season"].isin(seasons)] if "season" in d.columns else x[(x // 1_000_000).isin(seasons)]
    if regular_only:
        x = x[x // 10_000 % 100 == 2]
    return x.tolist()


def _with_playoffs(caveat: str, ids) -> str | None:
    return caveat if any(int(g) // 10_000 % 100 != 2 for g in ids) else None


def static_stamps(only=None) -> dict[str, dict]:
    """name -> a stamp plus `source`, what the date was read from. With `only`, just those
    names, so a file's time is read only for a file that still lacks its stamp. A missing
    input gives null with a caveat that says so, which the check accepts and the table shows."""
    out = {}

    def want(name):
        return only is None or name in only

    def put(name, through, status, source, season=None, caveat=None):
        f = WEB / name
        if through is None:
            caveat = caveat or "Its last game could not be read from the inputs on disk."
        out[name] = {"through": iso(through), "status": status, "season_start": season,
                     "caveat": caveat, "built_at": _mtime(f), "source": source}

    if want("linemates.json"):
        shifts = _ids(MART / "shifts.parquet", "game_id", (2025,))
        put("linemates.json", last_date(shifts, 2025)[0], "final", "shifts.parquet, 2025-26",
            2025, _with_playoffs("2025-26 including the playoffs.", shifts))
    if want("lines_xg.json"):
        feats = _ids(MART / "xg_features_v65.parquet", "game_id", (2025,))
        put("lines_xg.json", last_date(feats, 2025)[0], "final", "xg_features_v65.parquet, 2025-26",
            2025, _with_playoffs("2025-26 including the playoffs.", feats))
    if want("rapm.json"):
        ends = []
        for f in sorted(SEASON_FIX.glob("stints_*.parquet")):
            y = int(f.stem.split("_")[1])
            ends.append(last_date(_ids(f, "game", (y,)), y)[0])
        put("rapm.json", max((e for e in ends if e), default=None), "final",
            "stints_2010 to stints_2025 in staged/2026-12-season-fix/data",
            None, "2010-11 to 2025-26, regular season, pooled over a career. Not rebuilt nightly.")
    if want("rapm_diag.json"):
        put("rapm_diag.json", last_date(_ids(MART / "xg_features_v65.parquet", "game_id", (2025,)), 2025)[0],
            "final", "xg_features_v65.parquet, 2025-26", None,
            f"{UNREAD} A diagnostic table of the stint model.")
    if want("gar.json"):
        put("gar.json", last_date(_ids(MART / "component_events.parquet", "game_id", (2025,)), 2025)[0],
            "final", "component_events.parquet, 2025-26", None,
            f"{UNREAD} 2010-11 to 2025-26 pooled, playoffs included.")
    if want("clusters.json"):
        put("clusters.json", season_end(2025), "final",
            "team_game.parquet, the last regular-season game of 2025-26", 2025,
            "Built on 20 Nov 2026. A rerun on corrected data (ledger §36) failed for publication, "
            "so the groups are a label, not a finding.")
    if want("calibration.json"):
        older = last_date(_ids(OLDER_PBP / "play_by_play_2026.parquet", "game_id"), 2025)
        put("calibration.json", older[0], "final",
            "external/fastRhockey-nhl/play_by_play_2026.parquet", None,
            f"{UNREAD} 2010-11 to 2025-26 on the older play-by-play download, "
            f"{older[1]:,} games of 2025-26.")
    if want("toi_projection.json"):
        put("toi_projection.json", season_end(2025), "final",
            "shifts.parquet, the 2025-26 regular season", 2025,
            f"{UNREAD} Its line-up input came from the licensed feed that ended on 21 Nov 2026.")
    if want("fingerprints.json"):
        style = SEASON_FIX / "style_games.parquet"
        put("fingerprints.json", last_date(_ids(style, "game", (2025,)), 2025)[0] if style.exists() else None,
            "final", "staged/2026-12-season-fix/data/style_games.parquet, 2025-26", None,
            "The season in progress is not in the source files yet.")
    if want("odds.json"):
        # The odds carry the licensed feed's game ids, so their results and dates come from that
        # feed's own games spine. team_game.parquet no longer matches: its 2026-27 rows have
        # carried the league's ids since §30 (dictionary hazard 31). The document was built on
        # the day of its file time; games scored after that day are not in it.
        f = WEB / "odds.json"
        built_day = _mtime(f)[:10]
        spine = {}
        for season in (2025, 2026):
            for g in raw_each(RAW, f"games_{season}.pages.jsonl"):
                for line in raw_lines(g):
                    r = json.loads(line)
                    spine[int(r["id"])] = (iso(r["game_date"]), bool(r["postseason"]), r.get("home_score"))
        odds_ids = set()
        for season in (2025, 2026):
            for g in raw_each(RAW, f"odds_opening_{season}_b*.pages.jsonl"):
                for line in raw_lines(g):
                    r = json.loads(line)
                    if r.get("moneyline_home_odds") is not None and r.get("moneyline_away_odds") is not None:
                        odds_ids.add(int(r["game_id"]))
        scored = sorted((spine[g][0], g) for g in odds_ids if g in spine and not spine[g][1]
                        and spine[g][2] is not None and spine[g][0] and spine[g][0] < built_day)
        n_doc = json.loads(f.read_text()).get("coverage", {}).get("games_scored")
        left_out = ""
        # A result that arrived after the build is not in the document, and the newest game is
        # the one that was still being played: the document counts the first n_doc by date.
        if isinstance(n_doc, int) and len(scored) > n_doc:
            left_out = f"; {len(scored) - n_doc} later result(s) are left out, as the document does"
            scored = scored[:n_doc]
        put("odds.json", scored[-1][0] if scored else None, "closed",
            f"the licensed feed's games spine: {len(scored)} regular-season games with a line and a "
            f"result before {built_day}, the day of the build (the document says {n_doc}{left_out})",
            None, ODDS_CAVEAT)
    if want("shots.json"):
        days = sorted({iso(g["date"]) for g in json.loads((WEB / "shots.json").read_text())["games"] if g.get("date")})
        same_month = len(days) > 1 and days[0][:7] == days[-1][:7]
        when = (f"{int(days[0][8:])} and {int(days[-1][8:])} {date.fromisoformat(days[-1]).strftime('%b %Y')}"
                if same_month else f"{day_word(days[0])} to {day_word(days[-1])}" if days else "")
        n = {1: "one", 2: "two", 3: "three"}.get(len(days), str(len(days)))
        put("shots.json", days[-1] if days else None, "final", "shots.json, its own game list", 2025,
            f"A pilot of {n} games, {when}. The season's maps are on the Shots page.")
    if want("shots_index.json"):
        # build_shots_full.py stamps the index too; it is here so the file on disk carries the
        # stamp without a rebuild of 1,312 per-game maps.
        maps = json.loads((WEB / "shots_index.json").read_text())["games"]
        days = sorted(d for d in (iso(g["date"]) for g in maps) if d)
        put("shots_index.json", days[-1] if days else None, "final",
            "shots_index.json, its own game list", 2025,
            None if len(days) == len(maps) else f"{len(maps) - len(days)} of its {len(maps)} games have no date.")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="the data date on every document the site reads")
    ap.add_argument("--web", type=Path, default=WEB, help="the export folder, or a copy of it")
    ap.add_argument("--season", type=int, default=None, help="the season in progress, by start year")
    ap.add_argument("--stamp", action="store_true", help="stamp the documents no nightly builder writes")
    ap.add_argument("--quiet", action="store_true", help="failures and the summary line only")
    a = ap.parse_args()
    web = Path(a.web)
    if a.stamp and web.resolve() == WEB.resolve():
        need = []
        for f in sorted(web.glob("*.json")):
            try:
                doc = json.loads(f.read_text())
            except (OSError, ValueError):
                doc = {}
            if f.name in STATIC and not (isinstance(doc, dict) and all(k in doc for k in KEYS)):
                need.append(f.name)
        for name in STATIC:
            if name not in need:
                continue
            if not (web / name).exists():
                print(f"{name}: not on disk, not stamped")
                continue
            s = static_stamps({name})[name]
            f = web / name
            doc = json.loads(f.read_text())
            f.write_text(json.dumps({**doc, **{k: s[k] for k in STAMP_KEYS}}, separators=(",", ":")))
            print(f"stamped {name}: through {s['through']} | {s['status']} | season {s['season_start']} "
                  f"| built {s['built_at'][:10]} UTC\n    from {s['source']}\n    caveat: {s['caveat']}")
    season = current_season() if a.season is None else a.season
    files = sorted(web.glob("*.json"))
    fails = check(web, season)
    if not a.quiet:
        for f in files:
            try:
                doc = json.loads(f.read_text())
            except (OSError, ValueError):
                doc = {}
            if isinstance(doc, dict) and all(k in doc for k in KEYS):
                line = (f"  {f.name:24} {str(doc['through']):11} {str(doc['status']):7}"
                        f"{'' if doc.get('season_start') is None else str(doc['season_start']) + '  '}"
                        f"  {doc.get('caveat') or ''}")
                print(line[:170])
            else:
                print(f"  {f.name:24} no {', '.join(k for k in KEYS if k not in doc)}")
    print(f"data date check: {len(files)} documents, {len(files) - len(fails)} pass, {len(fails)} fail; "
          f"the league's last finished game of {season}-{str(season + 1)[-2:]} is {league_through(season)}")
    for x in fails:
        print("FAIL", x)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
