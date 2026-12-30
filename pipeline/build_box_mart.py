"""§17 Box-score mart — per player-game lines from the league's gamecenter
boxscores (nhl_direct.py --boxscores), and the per-season stat docs the
leaderboards read. Season <year> = <year>-<year+1>, so 2026 is 2026-27.

    python pipeline/build_box_mart.py
    -> hockey_mart/data/mart/box_player_game.parquet
    -> hockey_mart/data/export/web/box_seasons.json        index: seasons on disk
    -> hockey_mart/data/export/web/box_season_<year>.json  skater + goalie season totals
    -> hockey_mart/data/export/web/season_games.json       finished games, season in progress

A skater row carries goals, assists, points, plus_minus, pim, hits, shots,
blocks, shifts, takeaways, giveaways, pp_goals and toi; a goalie row saves,
shots_against, ga and the decision. Totals are counted stats, not adjusted:
a season in progress has fewer games than a finished one. The season docs
count the regular season only; the table keeps every game that is on disk.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "hockey_mart" / "data" / "raw_nhl"
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "hockey_mart"))
from rawio import each_file as raw_each, lines as raw_lines, resolve as raw_resolve  # noqa: E402
from nhl_direct import current_season  # noqa: E402 — one definition of "the season in progress"
from build_id_map import build_map, write_map  # noqa: E402
from docstamp import last_date, season_end, stamp  # noqa: E402 — the data date on each document

MIN_GP = 5  # a player appears on a season board after this many games


def to_s(mmss):
    try:
        mm, ss = str(mmss).split(":")
        return int(mm) * 60 + int(ss)
    except (ValueError, AttributeError):
        return np.nan


def rows_for_game(r, season):
    pbg = r["playerByGameStats"]
    gid = int(r["nhl_id"])
    out = []
    for side in ("homeTeam", "awayTeam"):
        team_abbrev = (r.get(side) or {}).get("abbrev") or (pbg.get(side) or {}).get("abbrev")
        for grp in ("forwards", "defense"):
            for p in (pbg.get(side) or {}).get(grp) or []:
                out.append({
                    "season": season, "game_id": gid, "side": side[:1].upper(),
                    "nhl_pid": p.get("playerId"), "name": (p.get("name") or {}).get("default"),
                    "team": team_abbrev, "pos": p.get("position"), "is_goalie": False,
                    "goals": p.get("goals"), "assists": p.get("assists"),
                    "points": p.get("points"), "plus_minus": p.get("plusMinus"),
                    "pim": p.get("pim"), "hits": p.get("hits"),
                    "shots": p.get("sog"), "blocks": p.get("blockedShots"),
                    "shifts": p.get("shifts"), "takeaways": p.get("takeaways"),
                    "giveaways": p.get("giveaways"), "pp_goals": p.get("powerPlayGoals"),
                    "toi_s": to_s(p.get("toi")),
                    "saves": None, "shots_against": None, "ga": None, "decision": None,
                })
        for p in (pbg.get(side) or {}).get("goalies") or []:
            sa = str(p.get("saveShotsAgainst") or "")
            sa_n = int(sa.split("/")[1]) if "/" in sa else np.nan
            saves = int(sa.split("/")[0]) if "/" in sa else np.nan
            out.append({
                "season": season, "game_id": gid, "side": side[:1].upper(),
                "nhl_pid": p.get("playerId"), "name": (p.get("name") or {}).get("default"),
                "team": team_abbrev, "pos": "G", "is_goalie": True,
                "goals": None, "assists": None, "points": None, "plus_minus": None,
                "pim": None, "hits": None, "shots": None, "blocks": None,
                "shifts": None, "takeaways": None, "giveaways": None, "pp_goals": None,
                "toi_s": to_s(p.get("toi")),
                "saves": saves, "shots_against": sa_n,
                "ga": p.get("goalsAgainst"),
                "decision": p.get("decision"),
            })
    return out


def load() -> tuple[pd.DataFrame, int, int]:
    """Every player-game on disk. Returns the frame, how many torn lines were
    skipped and how many duplicate player-games were dropped.

    A torn last line is what a puller killed mid-write leaves behind; its
    receipt was never written, so the game is pulled again in full. A
    duplicate is the same kill one call later, after the append and before
    the receipt: the last copy is kept.
    """
    frames, torn = [], 0
    for f in raw_each(RAW, "boxscores_*.pages.jsonl"):
        season = int(f.name.split("_")[1].split(".")[0])
        rows = []
        for line in raw_lines(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                torn += 1
                continue
            rows.extend(rows_for_game(r, season))
        frames.append(pd.DataFrame(rows))
    df = pd.concat(frames, ignore_index=True)
    before = len(df)
    df = df.drop_duplicates(["season", "game_id", "nhl_pid", "is_goalie"], keep="last")
    return df.reset_index(drop=True), torn, before - len(df)


def season_date(cur: pd.DataFrame, season: int) -> str | None:
    """The last game date among a season's box scores, read from the league's schedule.
    A season whose schedule file is not on disk takes its last game from the games spine."""
    last, _, _ = last_date(cur["game_id"], season)
    return last or season_end(season)


def season_doc(df: pd.DataFrame, season: int, in_progress: bool, idmap: dict) -> dict:
    # Regular season only (the owner's ruling of 2026-12-30). Until then the totals
    # counted the playoffs as well, while the league lists beside them on /leaders
    # never did: two "season totals" on one page with different meanings.
    cur = df[(df["season"] == season) & (df["game_id"].astype("int64") // 10_000 % 100 == 2)]
    sk = cur[~cur["is_goalie"]]
    skaters = sk.groupby("nhl_pid").agg(
        name=("name", "first"), team=("team", "last"), pos=("pos", "first"),
        gp=("game_id", "nunique"), goals=("goals", "sum"), assists=("assists", "sum"),
        points=("points", "sum"), plus_minus=("plus_minus", "sum"), pim=("pim", "sum"),
        hits=("hits", "sum"), blocks=("blocks", "sum"), shots=("shots", "sum"),
        takeaways=("takeaways", "sum"), giveaways=("giveaways", "sum"),
        pp_goals=("pp_goals", "sum"), toi_min=("toi_s", lambda s: round(s.sum() / 60, 1)),
    ).reset_index()
    skaters = skaters[skaters["gp"] >= MIN_GP].sort_values("points", ascending=False)

    gl = cur[cur["is_goalie"]]
    goalies = gl.groupby("nhl_pid").agg(
        name=("name", "first"), team=("team", "last"), gp=("game_id", "nunique"),
        wins=("decision", lambda s: int((s == "W").sum())), saves=("saves", "sum"),
        shots_against=("shots_against", "sum"), ga=("ga", "sum"),
        toi_min=("toi_s", lambda s: round(s.sum() / 60, 1)),
    ).reset_index()
    goalies = goalies[goalies["gp"] >= MIN_GP]
    goalies["save_pctg"] = (goalies["saves"] / goalies["shots_against"].replace(0, np.nan)).round(3)
    goalies["gaa"] = (goalies["ga"] / (goalies["toi_min"] * 60).replace(0, np.nan) * 3600).round(2)
    goalies = goalies.sort_values("save_pctg", ascending=False)
    head = {
        "season": f"{season}-{str(season + 1)[-2:]}", "in_progress": in_progress,
        "n_games": int(cur["game_id"].nunique()), "n_player_games": int(len(cur)),
        "min_gp": MIN_GP,
    }
    # the data date: the last game these totals count, the season's last regular-season game
    head = {**head, **stamp(season_date(cur, season), "live" if in_progress else "final", season)}
    # to_json turns NaN and None into null: no bare NaN can reach the page.
    # pid = the player page's (BDL) id, or null when the player has no page.
    skater_rows = json.loads(skaters.to_json(orient="records"))
    goalie_rows = json.loads(goalies.to_json(orient="records"))
    for r in skater_rows + goalie_rows:
        r["pid"] = idmap.get(int(r["nhl_pid"]))
    return {**head, "skaters": skater_rows, "goalies": goalie_rows}


def season_games(season: int) -> dict:
    """Finished games of the season in progress, oldest first."""
    path = RAW / f"season_games_{season}.pages.jsonl"
    if not path.exists():
        return {}
    rows = sorted((json.loads(l) for l in raw_lines(path)),
                  key=lambda r: (r["date"], r["nhl_id"]))
    period = lambda r: r.get("period") or 3
    return {"season": f"{season}-{str(season + 1)[-2:]}",
            "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **stamp(rows[-1]["date"] if rows else None, "live", season),
            "games": [{"id": r["nhl_id"], "date": r["date"], "home": r["home"], "away": r["away"],
                       "hs": r["hs"], "as": r["as"], "ot": period(r) > 3, "so": period(r) >= 5}
                      for r in rows]}


def scheduled_games(season: int) -> int | None:
    """Regular-season games on the season's schedule, or None if the season was never swept.
    The season docs count the regular season only, so the completeness gate below does too."""
    path = raw_resolve(RAW / f"schedule_{season}.pages.jsonl")
    if not path:
        return None
    return sum(1 for line in raw_lines(path) if json.loads(line)["nhl_id"] // 10_000 % 100 == 2)


def main() -> int:
    if not raw_each(RAW, "boxscores_*.pages.jsonl"):
        print("no boxscores on disk — run hockey_mart/nhl_direct.py --boxscores <season>")
        return 1
    df, torn, dupes = load()
    MART.mkdir(parents=True, exist_ok=True)
    df.to_parquet(MART / "box_player_game.parquet", index=False)
    idmap = build_map(df)          # league id -> player-page id, for the links
    write_map(idmap)

    now = current_season()
    index, listed, left_out, current_stamp = [], [], [], None
    for season in sorted(df["season"].unique(), reverse=True):
        season = int(season)
        doc = season_doc(df, season, in_progress=season == now, idmap=idmap)
        # A past season goes on the site only once every game on its schedule
        # is on disk. The history pull works one season at a time, and a
        # half-pulled season would read as a complete one.
        scheduled = scheduled_games(season)
        if season != now and scheduled is not None and doc["n_games"] < scheduled:
            left_out.append(f"{doc['season']} {doc['n_games']}/{scheduled}")
            continue
        (WEB / f"box_season_{season}.json").write_text(json.dumps(doc, separators=(",", ":")))
        listed.append(season)
        index.append({"season": int(season), "label": doc["season"], "in_progress": doc["in_progress"],
                      "through": doc["through"], "status": doc["status"],
                      "n_games": doc["n_games"], "skaters": len(doc["skaters"]),
                      "goalies": len(doc["goalies"]),
                      "linked": sum(1 for r in doc["skaters"] + doc["goalies"] if r["pid"])})
        if season == now:
            current_stamp = {k: doc[k] for k in ("through", "status", "season_start", "caveat", "built_at")}
    (WEB / "box_seasons.json").write_text(json.dumps(
        {"current": now, "seasons": index, **(current_stamp or stamp(None, "live", now))},
        separators=(",", ":")))
    games = season_games(now)
    if games:
        (WEB / "season_games.json").write_text(json.dumps(games, separators=(",", ":")))
    for stale in WEB.glob("box_season_*.json"):   # docs for seasons no longer listed
        if int(stale.stem.split("_")[-1]) not in listed:
            stale.unlink()
    for stale in WEB.glob("box_totals.json"):     # replaced by the per-season docs
        stale.unlink()
    if left_out:
        print("not listed, history pull incomplete: " + ", ".join(left_out))

    print(f"box_player_game.parquet: {len(df):,} player-games, {df['game_id'].nunique():,} games, "
          f"seasons {index[-1]['label']} to {index[0]['label']} | torn lines skipped {torn} | "
          f"duplicates dropped {dupes}")
    for s in index[:3]:
        print(f"  {s['label']}{' (in progress)' if s['in_progress'] else ''}: {s['n_games']} games, "
              f"{s['skaters']} skaters, {s['goalies']} goalies, {s['linked']} link to a player page")
    print(f"season_games.json: {len(games.get('games', []))} finished games"
          f" through {games['games'][-1]['date'] if games.get('games') else '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
