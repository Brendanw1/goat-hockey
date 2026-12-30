"""Build the player-profile surface: registry bios + shiftcharts usage +
leaderboard appearances + pilot shot counts.

    python pipeline/build_players.py             # -> data/export/web/players.json
    python pipeline/build_players.py --no-edge   # leave the skating block out

Rows carry both ids: `pid` is the page, `nhl_pid` is the league's. Everything
joins on `nhl_pid`; names are only ever compared inside build_id_map.py. Run
build_id_map.py and build_xg_surface.py after this one.

Usage comes from the NHL-direct shiftcharts (games pulled so far — an
in-progress season; coverage stated honestly in the doc). Duration strings
"mm:ss" per shift; TOI summed per player per game. Leaderboard places come
from the league boards in `leaders.json`, the same ones the nightly puts on
these pages (`build_stats.py`: each category's own direction and floor, top
50). Shot counts from the pilot shots doc (two games of October 2025; the season's
maps are the per-game files under shots/).

Every document carries its data date (pipeline/docstamp.py). This one is a finished
season, 2025-26 including the playoffs; its leaderboard chips are refreshed nightly
by build_stats.py and carry the Leaders page's date.
"""

import json
import pandas as pd
from collections import Counter, defaultdict
from datetime import date
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_id_map import league_people, match_registry, registry  # noqa: E402
from rawio import each_file as raw_each, lines as zst_lines  # noqa: E402
from docstamp import last_date, stamp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "hockey_mart" / "data" / "raw_nhl"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
MART = ROOT / "hockey_mart" / "data" / "mart"


def parse_dur(s: str) -> int:
    """"mm:ss" -> seconds; already-numeric strings pass through."""
    try:
        mm, ss = s.split(":")
        return int(mm) * 60 + int(ss)
    except (ValueError, AttributeError):
        return 0


def main() -> None:
    # who is who: registry bios, league ids, and the one match between them
    box = pd.read_parquet(MART / "box_player_game.parquet")
    bios = registry()
    league = league_people(box)
    nhl_of = match_registry(bios, league)
    # the team each player dressed for, by game (the shooting team on a blocked shot, below)
    b25 = box[box["game_id"] // 1_000_000 == 2025]
    team_of_game = {(int(g), int(p)): t for g, p, t in b25[["game_id", "nhl_pid", "team"]].itertuples(index=False) if p == p}
    now = int(box["season"].max())
    dressed_now = set(box[(box["season"] == now) & (box["toi_s"] > 0)]["nhl_pid"].dropna().astype(int))

    # shiftcharts usage, by league id. Real shifts only (typeCode 517): the
    # feed also lists each goal as a zero-length row. Period 5 is the shootout
    # in the regular season but second overtime in the playoffs. An exact
    # repeat of a shift counts once (about 60 games list every shift twice), and
    # a shift counts only if the player dressed for that game: the league's file
    # for 2025020565 (BUF @ NJD) also holds a VGK-SJS game.
    dressed = set(zip(box["game_id"], box["nhl_pid"]))
    game_toi = defaultdict(lambda: defaultdict(int))
    shifts = Counter()
    games, seen = set(), set()
    for line in zst_lines(RAW / "nhl_shiftcharts_2025.pages.jsonl"):
        r = json.loads(line)
        games.add(r["nhl_id"])
        nhl, sec = r.get("playerId"), parse_dur(r.get("duration") or "")
        k = (r["nhl_id"], nhl, r.get("period"), r.get("startTime"), r.get("endTime"))
        shootout = r.get("period") == 5 and str(r["nhl_id"])[4:6] == "02"
        if r.get("typeCode") != 517 or not sec or shootout or k in seen or k[:2] not in dressed:
            continue
        seen.add(k)
        game_toi[nhl][r["nhl_id"]] += sec
        shifts[nhl] += 1
    games_pulled = len(games)

    # leaderboard places: the same ones the nightly writes onto these pages
    # (build_stats.py builds leaders.json and refreshes the chips each morning).
    # Until 2026-12-29 this read the balldontlie leaders file instead, which
    # ranked every category from high to low (the worst goals-against average came
    # first), kept every rank (a fourth-liner came out 702nd in goals), and had
    # stopped at the end of the trial.
    appear = defaultdict(dict)  # pid -> {f"{season}_{cat}": {rank, value}}
    leaders_path = next((p for p in (OUT / "leaders.json", ROOT / "hockey_mart" / "data" / "export" / "web" / "leaders.json")
                         if p.exists()), None)
    if leaders_path is None:
        raise SystemExit("leaders.json not found: run pipeline/build_stats.py first")
    for cat, rows in json.loads(leaders_path.read_text())["player"].items():
        for i, r in enumerate(rows, 1):
            if r.get("pid"):
                appear[r["pid"]][cat] = {"rank": i, "value": r["value"]}

    # pilot shot counts (the shots doc carries league ids)
    shot_n = Counter(s["pid"] for s in json.loads((OUT / "shots.json").read_text())["shots"] if s.get("pid"))

    # one page per person: everyone in the registry with ice time in 2025-26 or
    # this season or a leaderboard rank, then everyone else with ice time in
    # either season, under his league id
    today = date.today()
    pages = [(pid, nhl_of.get(pid), bio) for pid, bio in bios.items()]
    known = set(nhl_of.values())
    for nhl in sorted((set(game_toi) | dressed_now) - known):
        p = league[nhl]
        pages.append((nhl, nhl, {"name": p["name"], "pos": p["pos"], "shoots": p["shoots"], "h": None,
                                 "w": None, "birth": p["birth"], "birthplace": None, "team": p["team"]}))
    players = []
    for pid, nhl, bio in pages:
        per_game = game_toi.get(nhl, {})
        if not per_game and nhl not in dressed_now and pid not in appear:
            continue
        gp, toi, n_shift = len(per_game), sum(per_game.values()), shifts[nhl]
        players.append({
            "pid": pid, "nhl_pid": nhl, **{k: bio[k] for k in ("name", "pos", "shoots", "h", "w", "birth", "birthplace")},
            "team": bio["team"] or (league[nhl]["team"] if nhl else None),
            "age": (today - date.fromisoformat(bio["birth"])).days // 365 if bio["birth"] else None,
            "usage": {
                "games": gp,
                "toi_min": round(toi / 60),
                "toi_pg": round(toi / 60 / gp, 1) if gp else None,
                "shifts": n_shift,
                "shift_pg": round(n_shift / gp, 1) if gp else None,
                "avg_shift_s": round(toi / max(1, n_shift)),
                "games_covered": games_pulled,
            },
            "game_toi": [[g, round(t / 60, 1)] for g, t in sorted(per_game.items())[-15:]],
            "leaders": appear.get(pid, {}),
            "shots_pilot": shot_n[nhl],
        })
    players.sort(key=lambda p: -(p["usage"]["toi_min"] or 0))

    # on-ice impact descriptives from the corrected external pbp (pure
    # counting, no model): CF/CA/GF/GA per player while on ice, and the scraped
    # model's xG share where it has a value. Regular season, no shootouts, the
    # whole season: the same 1,312 games as the shot maps. On a blocked shot
    # the shooting team is the one the named shooter dressed for. The event
    # label is no fixed convention in this folder (build_shots_full.py), and
    # until 2026-12-29 this read the older folder, which stopped at 1,260 games.
    import pyarrow.parquet as pq
    slots = [f"{side}_on_{i}_id" for side in ("home", "away") for i in range(1, 8)]
    pbp = pq.read_table(ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl-v2" / "play_by_play_2026.parquet",
                        columns=["game_id", "period_type", "home_abbr", "away_abbr", "event_team_abbr", "event", "event_player_1_id", "xg", *slots]).to_pandas()
    ATT = ("Shot", "Goal", "Missed Shot", "Blocked Shot")
    ev = pbp[(pbp["game_id"].astype("int64") // 10_000 % 100 == 2)
             & (pbp["period_type"] != "SHOOTOUT") & pbp["event"].isin(ATT)].copy()
    shooting = [team_of_game.get((int(g), int(p))) if b and p == p else t
                for b, g, p, t in zip((ev["event"] == "Blocked Shot"), ev["game_id"],
                                      ev["event_player_1_id"], ev["event_team_abbr"])]
    ev["shooting_team"] = shooting
    ev = ev[(ev["shooting_team"] == ev["home_abbr"]) | (ev["shooting_team"] == ev["away_abbr"])].copy()
    ev["is_goal"] = ev["event"] == "Goal"
    # vectorized attribution: one row per skater on the ice per attempt
    L = pd.concat(
        [ev[[f"{side}_on_{i}_id", "home_abbr", "away_abbr", "shooting_team",
             "event", "xg", "is_goal"]].dropna(subset=[f"{side}_on_{i}_id"])
         .rename(columns={f"{side}_on_{i}_id": "pid"})
         .assign(side=side) for side in ("home", "away") for i in range(1, 8)],
        ignore_index=True,
    )
    L["pid"] = L["pid"].astype(int)
    L["own_abbr"] = L["home_abbr"].where(L["side"] == "home", L["away_abbr"])
    L["is_shooting"] = L["shooting_team"] == L["own_abbr"]
    L["xg"] = L["xg"].fillna(0.0)

    g = L.groupby(["pid", "is_shooting"])
    counts = g.size().unstack(fill_value=0)
    goals = L[L["is_goal"]].groupby(["pid", "is_shooting"]).size().unstack(fill_value=0)
    xg_sums = L.groupby(["pid", "is_shooting"])["xg"].sum().unstack(fill_value=0.0)

    # EDGE skating data (league api-web edge/skater-detail, pulled per NHL id,
    # season and game type into edge_skater_detail_<season><season+1>_<gt>;
    # 22+ mph bursts from edge_skater_speed_*). Regular season only — the page
    # shows season totals — keyed by the player's league id and by start year, which is what the page labels. Read through rawio: a
    # finished season exists only as .zst, and a tier being pulled is appended
    # to while this runs, so a torn last line is skipped and counted.
    edge_by_id = defaultdict(dict)
    bad_lines = 0

    def edge_rows(pattern: str):
        nonlocal bad_lines
        for f in raw_each(RAW, pattern):
            for line in zst_lines(f):
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    bad_lines += 1
                    continue
                if r.get("game_type", 2) == 2 and r.get("nhl_pid"):
                    yield r["nhl_pid"], str(r.get("season"))[:4], r

    for key, season, r in edge_rows("edge_skater_detail_*.pages.jsonl"):
        ss = r.get("skatingSpeed") or {}
        sm = ss.get("speedMax") or {}
        bo = ss.get("burstsOver20") or {}
        td = r.get("totalDistanceSkated") or {}
        ts = r.get("topShotSpeed") or {}
        ov = sm.get("overlay") or {}
        zt = r.get("zoneTimeDetails") or {}
        edge_by_id[key][season] = {
            "gp": (r.get("player") or {}).get("gamesPlayed"),
            "speed_max_mph": sm.get("imperial"),
            "speed_pct": sm.get("percentile"),
            "speed_game": (f"{(ov.get('awayTeam') or {}).get('abbrev')} @ "
                           f"{(ov.get('homeTeam') or {}).get('abbrev')} "
                           f"{ov.get('gameDate', '')[:10]}" if ov else None),
            "bursts_20plus": bo.get("value"),
            "bursts_pct": bo.get("percentile"),
            "distance_mi": td.get("imperial"),
            "distance_pct": td.get("percentile"),
            "top_shot_mph": ts.get("imperial"),
            "top_shot_pct": ts.get("percentile"),
            "oz_ev_pct": zt.get("offensiveZoneEvPercentile"),
        }
    for key, season, r in edge_rows("edge_skater_speed_*.pages.jsonl"):
        if season in edge_by_id[key]:
            b22 = (r.get("skatingSpeedDetails") or {}).get("burstsOver22") or {}
            edge_by_id[key][season]["bursts_22"] = b22.get("value")
    if bad_lines:
        print(f"EDGE: {bad_lines} unreadable line(s) skipped — a tier mid-pull?")
    print(f"EDGE: {sum(len(v) for v in edge_by_id.values())} skater-seasons for "
          f"{len(edge_by_id)} players, seasons {sorted({s for v in edge_by_id.values() for s in v})}")
    for p in players:
        nhl_pid = p["nhl_pid"]
        # EDGE attaches by the player's own id, independent of the impact
        # floor below. Until 2026-12-23 this read edge_by_id[key] with the
        # parse loop's leftover key: every player got the last row's EDGE.
        if nhl_pid in edge_by_id and "--no-edge" not in sys.argv:
            p["edge"] = edge_by_id[nhl_pid]
        if nhl_pid is None or nhl_pid not in counts.index:
            continue
        toi = sum(game_toi.get(nhl_pid, {}).values())
        if toi < 1200:   # ≥ 20 on-ice minutes
            continue
        row_c, row_g, row_x = counts.loc[nhl_pid], goals.loc[nhl_pid] if nhl_pid in goals.index else None, xg_sums.loc[nhl_pid] if nhl_pid in xg_sums.index else None
        c = int(row_c.get(True, 0)); a = int(row_c.get(False, 0))
        g_f = int(row_g.get(True, 0)) if row_g is not None else 0
        g_a = int(row_g.get(False, 0)) if row_g is not None else 0
        x_f = float(row_x.get(True, 0.0)) if row_x is not None else 0.0
        x_a = float(row_x.get(False, 0.0)) if row_x is not None else 0.0
        p["impact"] = {
            "cf": c, "ca": a,
            "cf_pct": round(100 * c / (c + a), 1) if c + a else None,
            "gf": g_f, "ga": g_a,
            "gf_pct": round(100 * g_f / (g_f + g_a), 1) if g_f + g_a else None,
            "xgf": round(x_f, 1), "xca": round(x_a, 1),
            "xg_share": round(100 * x_f / (x_f + x_a), 1) if x_f + x_a else None,
            "on_toi_min": round(toi / 60),
        }

    through, dated, total = last_date(games, 2025)
    doc = {
        "season": 2025,
        "coverage": {"games_pulled": games_pulled, "note":
                     f"Usage from NHL-direct shiftcharts (league API): {games_pulled} "
                     "games incl. playoffs of the completed 2025-26 season. "
                     "Season totals, not partials."},
        "players": players,
        **stamp(through, "final", 2025, caveat=(
            "The 2025-26 season, playoffs included. NHL EDGE figures are regular season, "
            "2021-22 to 2026-27, as pulled on 25 Dec 2026. The leaderboard ranks are refreshed "
            "nightly and carry the date on the Leaders page.")),
    }
    if dated != total:
        print(f"note: {total - dated} of {total} shift-chart games have no date on the league schedule")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "players.json").write_text(json.dumps(doc, separators=(",", ":")))
    with_toi = sum(1 for p in players if p["usage"]["games"] > 0)
    print(f"players.json: {len(players)} players ({with_toi} with shift usage, "
          f"{sum(1 for p in players if p['leaders'])} with leaderboard ranks), "
          f"{games_pulled} games coverage")
    top = players[0]
    print(f"TOI leader: {top['name']} — {top['usage']['toi_min']} min in "
          f"{top['usage']['games']} games")


if __name__ == "__main__":
    main()
