"""Build the stats surfaces: team statistics with splits, player/team
leaderboards, and the §5 odds calibration.

    python pipeline/build_stats.py          # writes data/export/web/{stats,leaders}.json
    python pipeline/build_stats.py --odds   # also odds.json, a closed study (§5) keyed on
                                            # BDL game ids; the odds feed ended 2026-11-21

Since §30 the season in progress is read from the league's files, so this runs nightly.

Descriptive only; the odds calibration is judged against §5's pre-registered
gates (monotonic buckets, >=5pt spread, n>=30) and the verdict is stamped
into the odds doc.
"""

import json
from collections import defaultdict
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import each_file as raw_each, lines as raw_lines  # noqa: E402
from build_games_mart import LEAGUE_FROM, league_games, league_periods  # noqa: E402
from docstamp import ODDS_CAVEAT, stamp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data"
RAW = MART / "raw"
OUT = MART / "export" / "web"
SEASON = LEAGUE_FROM
RAW_NHL = MART / "raw_nhl"
GAA_GAMES = 25   # the league's floor for a full season's GAA table, scaled by games played


def teams_map() -> dict:
    rows = [json.loads(l) for l in raw_lines(RAW / "teams.pages.jsonl")]
    return {r["id"]: {"abbr": r["tricode"], "name": r["full_name"]} for r in rows}


def standings_ctx() -> dict:
    out = {}
    for l in raw_lines(RAW / "standings_2026.pages.jsonl"):
        s = json.loads(l)
        out[s["team"]["id"]] = {"conf": s["conference_name"], "div": s["division_name"]}
    return out


def american_to_prob(ml: int) -> float:
    return abs(ml) / (abs(ml) + 100) if ml < 0 else 100 / (ml + 100)


def build_stats(teams_map, ctx) -> dict:
    tg = pd.read_parquet(MART / "mart" / "team_game.parquet")
    reg = tg[(~tg["postseason"]) & (tg["season"] == SEASON)].copy()
    ts = pd.read_parquet(MART / "mart" / "team_season.parquet")
    cur = ts[(ts["season"] == SEASON)].set_index("team_id")

    # period splits for the season (correct cross join pattern from §4)
    pdf = league_periods(SEASON)
    mirror = pdf[["game_id", "period", "team_id", "goals"]].rename(
        columns={"team_id": "opp_id", "goals": "opp_goals"})
    pdf = pdf.merge(mirror, on=["game_id", "period"])
    pdf = pdf[pdf["team_id"] != pdf["opp_id"]]
    pdf["gd"] = pdf["goals"] - pdf["opp_goals"]
    period_pg = pdf.groupby(["team_id", "period"]).apply(
        lambda d: pd.Series({"gpg": d["goals"].sum() / d["game_id"].nunique(),
                             "gdpg": d["gd"].sum() / d["game_id"].nunique()}),
        include_groups=False)

    rows = []
    for tid, r in cur.iterrows():
        tm = teams_map.get(tid, {"abbr": "?", "name": "?"})
        g = reg[reg["team_id"] == tid].sort_values(["game_date", "id"])

        def rec(d):
            if len(d) == 0:
                return None
            w = int((d["gf"] > d["ga"]).sum())
            # regulation losses only: an overtime loss belongs in otl, not in both
            l = int(((d["gf"] < d["ga"]) & (d["period"] <= 3)).sum())
            otl = int(((d["gf"] < d["ga"]) & (d["period"] > 3)).sum())
            return {"gp": len(d), "w": w, "l": l, "otl": otl,
                    "gf_pg": round(d["gf"].mean(), 2), "ga_pg": round(d["ga"].mean(), 2)}

        home = rec(g[g["is_home"]])
        away = rec(g[~g["is_home"]])
        b2b = rec(g[g["is_b2b"]])
        rested = rec(g[g["rest_days"] >= 3])
        last10 = rec(g.tail(10))
        ot_w = int(r["row"]) - int(r["rw"])          # OT wins
        so_w = int(r["w"]) - int(r["row"])           # SO wins
        # streak: walk backwards
        streak = None
        if len(g):
            res = ["W" if f > a else "OT" if p > 3 else "L"
                   for f, a, p in zip(g["gf"], g["ga"], g["period"])]
            cur_res = res[-1]
            n = 0
            for v in reversed(res):
                if v == cur_res:
                    n += 1
                else:
                    break
            streak = {"type": cur_res, "n": n}
        pg = period_pg.loc[tid] if tid in period_pg.index.get_level_values(0) else None

        rows.append({
            "abbr": tm["abbr"], "name": tm["name"], "id": int(tid),
            "conf": ctx.get(tid, {}).get("conf"), "div": ctx.get(tid, {}).get("div"),
            "gp": int(r["gp"]), "w": int(r["w"]), "l": int(r["l"]), "otl": int(r["otl"]),
            "pts": int(r["pts"]), "pts_pct": round(r["pts"] / (2 * r["gp"]), 3),
            "rw": int(r["rw"]), "row": int(r["row"]), "ot_w": ot_w, "so_w": so_w,
            "otl_n": int(r["otl"]),
            "gf": int(r["gf"]), "ga": int(r["ga"]), "gd": int(r["gd"]),
            "gpg": round(r["gf"] / r["gp"], 2), "gapg": round(r["ga"] / r["gp"], 2),
            "ppg_pct": round(r["pts"] / (2 * r["gp"]), 3),
            "home": home, "away": away, "b2b": b2b, "rested": rested,
            "last10": last10, "streak": streak,
            "periods": {f"p{p}_{k}": round(float(v), 2)
                        for p in (1, 2, 3)
                        for k, v in (pg.loc[p].to_dict() if pg is not None else {}).items()},
        })
    rows.sort(key=lambda x: (-x["pts"], x["gp"], -x["rw"], x["abbr"]))   # the league's order for ties
    return {"season": SEASON, "teams": rows, **stamp(reg["game_date"].max(), "live", SEASON)}


def build_leaders() -> dict:
    """Category tops for last season and this one, regular season, counted from the
    league's box scores. Game-winning goals are not in a box score and are left out."""
    ids = {}
    for r in json.loads((OUT / "players.json").read_text())["players"]:
        if r["nhl_pid"]:
            ids[int(r["nhl_pid"])] = (r["pid"], r["name"])
    names = {t["id"]: t for t in (json.loads(x) for x in raw_lines(RAW / "teams.pages.jsonl"))}
    players, teams = {}, {}
    through = None
    for season in (SEASON - 1, SEASON):
        box = pd.read_parquet(MART / "mart" / "box_player_game.parquet",
                              filters=[("season", "==", season)])
        box = box[box["game_id"] // 10_000 % 100 == 2].sort_values("game_id")
        box["wins"] = box["decision"].eq("W").astype(int)
        # a shutout belongs to a goalie who played the whole game without one against
        solo = box[box["is_goalie"] & (box["toi_s"] > 0)].groupby(["game_id", "side"])["nhl_pid"]\
            .transform("size")
        box["shutouts"] = (box["is_goalie"] & box["ga"].eq(0) & (box["toi_s"] > 0)
                           & solo.reindex(box.index).eq(1)).astype(int)
        t = box.groupby("nhl_pid").agg(
            name=("name", "last"), team=("team", "last"), pos=("pos", "last"),
            goalie=("is_goalie", "max"), points=("points", "sum"), goals=("goals", "sum"),
            assists=("assists", "sum"), plus_minus=("plus_minus", "sum"),
            penalty_minutes=("pim", "sum"), power_play_goals=("pp_goals", "sum"),
            wins=("wins", "sum"), shutouts=("shutouts", "sum"), ga=("ga", "sum"),
            toi=("toi_s", "sum"), gp=("toi_s", lambda x: int((x > 0).sum())))
        t["time_on_ice_per_game"] = (t["toi"] / t["gp"].clip(lower=1)).round()
        t["goals_against_average"] = (t["ga"] * 3600 / t["toi"].clip(lower=1)).round(2)
        club_games = box.groupby("team")["game_id"].nunique().median()
        skater, goalie = t[~t["goalie"].astype(bool)], t[t["goalie"].astype(bool)]
        floor = goalie[goalie["gp"] >= GAA_GAMES * club_games / 82]
        boards = [(skater, c, False) for c in ("points", "goals", "assists", "plus_minus",
                                               "penalty_minutes", "power_play_goals",
                                               "time_on_ice_per_game")]
        boards += [(goalie, "wins", False), (goalie, "shutouts", False),
                   (floor, "goals_against_average", True)]
        for frame, col, low_first in boards:
            top = frame.sort_values([col, "gp", "name"], ascending=[low_first, True, True]).head(50)
            players[f"{season}_{col}"] = [
                {"name": ids.get(int(i), (None, r["name"]))[1], "value": float(r[col]),
                 "pos": r["pos"], "pid": ids.get(int(i), (None,))[0], "team": r["team"]}
                for i, r in top.iterrows()]
        try:
            teams |= team_leaders(season, names)
        except FileNotFoundError:
            pass
        through = str(league_games(season)["game_date"].max())[:10]
    return {"player": players, "team": teams, "gaa_floor": GAA_GAMES,
            **stamp(through, "live", SEASON)}


def team_leaders(season: int, names: dict) -> dict:
    """Power play, penalty kill, faceoffs and goals against, summed over games."""
    games = league_games(season)
    games = games[~games["postseason"]].set_index("id")
    tot = defaultdict(lambda: defaultdict(float))
    for line in raw_lines(RAW_NHL / f"game_stats_{season}.pages.jsonl"):
        r = json.loads(line)
        if r["nhl_id"] not in games.index:
            continue
        g = games.loc[r["nhl_id"]]
        side = [int(g["home_team"]), int(g["away_team"])]
        score = [g["home_score"], g["away_score"]]
        for i in (0, 1):
            me, opp = tot[side[i]], tot[side[1 - i]]
            me["gp"] += 1
            me["ga"] += score[1 - i]
            made, tries = map(int, r["stats"]["powerPlay"][i].split("/"))
            me["ppg"] += made
            me["ppo"] += tries
            opp["pkg"] += made
            opp["pko"] += tries
            won, taken = map(int, r["stats"]["faceoffWins"][i].split("/"))
            me["fow"] += won
            me["fot"] += taken
    calc = {"goals_against_per_game": lambda t: t["ga"] / t["gp"],
            "power_play_percentage": lambda t: t["ppg"] / max(t["ppo"], 1),
            "penalty_kill_percentage": lambda t: 1 - t["pkg"] / max(t["pko"], 1),
            "faceoff_win_percentage": lambda t: t["fow"] / max(t["fot"], 1)}
    out = {f"{season}_{k}": sorted(
        [{"name": names[i]["full_name"], "abbr": names[i]["tricode"], "value": round(f(t), 6)}
         for i, t in tot.items()], key=lambda x, up=(k == "goals_against_per_game"):
        x["value"] if up else -x["value"]) for k, f in calc.items()}
    ts = pd.read_parquet(MART / "mart" / "team_season.parquet")
    ts = ts[ts["season"] == season].sort_values("pts", ascending=False)
    out[f"{season}_points"] = [{"name": names[i]["full_name"], "abbr": names[i]["tricode"],
                                "value": int(p)} for i, p in zip(ts["team_id"], ts["pts"])]
    return out


def build_odds(before: str = "2026-11-15") -> dict:
    """§5 odds calibration — one observation PER GAME (vendor-averaged implied
    probabilities), not per vendor row: vendors on the same game are correlated
    and inflating n with them is fake precision (the §5 first-run bug).

    The study is closed: it counts the games that had a result when it was built,
    those dated before `before`, so a rerun reproduces the published document
    exactly (checked 2026-12-30: 66 games, every figure equal). Results and dates
    come from the licensed feed's own games spine, whose ids the odds carry. Until
    that day this read team_game.parquet instead, whose 2026-27 rows have carried
    the league's game ids since §30: a rerun then found 53 of the 66 games and said
    nothing (dictionary hazard 31)."""
    res_map, date_of = {}, {}
    for season in (2025, 2026):
        for f in raw_each(RAW, f"games_{season}.pages.jsonl"):
            for line in raw_lines(f):
                g = json.loads(line)
                if g["postseason"] or g.get("home_score") is None:
                    continue
                res_map[int(g["id"])] = bool(g["home_score"] > g["away_score"])
                date_of[int(g["id"])] = str(g["game_date"])[:10]

    def p(ml):
        return abs(ml) / (abs(ml) + 100) if ml < 0 else 100 / (ml + 100)

    games = defaultdict(list)
    seasons_of = {}
    vendors = defaultdict(int)
    for season in (2025, 2026):
        for f in raw_each(RAW, f"odds_opening_{season}_b*.pages.jsonl"):
            for line in raw_lines(f):
                r = json.loads(line)
                vendors[r.get("vendor") or "?"] += 1
                hl, al = r.get("moneyline_home_odds"), r.get("moneyline_away_odds")
                if hl is None or al is None:
                    continue
                games[r["game_id"]].append((int(hl), int(al)))
                seasons_of[r["game_id"]] = season

    buckets = {"0.50-0.55": [], "0.55-0.60": [], "0.60-0.65": [],
               "0.65-0.70": [], "0.70-1.00": []}
    by_season = defaultdict(lambda: [0, 0])
    matched = 0
    matched_dates = []
    for gid, lines in games.items():
        if int(gid) not in res_map or (before and date_of[int(gid)] >= before):
            continue
        matched += 1
        matched_dates.append(date_of[int(gid)])
        phome = sum(p(hl) / (p(hl) + p(al)) for hl, al in lines) / len(lines)
        pfav = max(phome, 1 - phome)
        fav_won = (res_map[int(gid)] == (phome >= 0.5))
        b = ("0.50-0.55" if pfav <= 0.55 else "0.55-0.60" if pfav <= 0.60
             else "0.60-0.65" if pfav <= 0.65 else "0.65-0.70" if pfav <= 0.70
             else "0.70-1.00")
        buckets[b].append(fav_won)
        ssn = seasons_of[gid]
        by_season[ssn][0] += 1
        by_season[ssn][1] += fav_won

    calib, rates = [], []
    for b, wins in buckets.items():
        if wins:
            r = round(100 * sum(wins) / len(wins), 1)
            calib.append({"bucket": b, "n": len(wins), "fav_win_pct": r,
                          "small_n": len(wins) < 30})
            rates.append(r)
    monotonic = all(rates[i] <= rates[i + 1] for i in range(len(rates) - 1)) and len(rates) >= 2
    spread = rates[-1] - rates[0] if len(rates) >= 2 else 0
    big = bool(calib) and all(c["n"] >= 30 for c in calib)
    ok = monotonic and spread >= 5 and big
    all_fav = [w for wins in buckets.values() for w in wins]
    totals = []
    for season in (2025, 2026):
        for f in raw_each(RAW, f"odds_opening_{season}_b*.pages.jsonl"):
            for line in raw_lines(f):
                r = json.loads(line)
                if r.get("total_value"):
                    try:
                        totals.append(float(r["total_value"]))
                    except ValueError:
                        pass
    return {
        "seasons": "2025-2026",
        "coverage": {"games_with_odds": len(games), "games_scored": matched,
                     "coverage_pct": round(100 * len(games) / 2700, 1),
                     "vendors": dict(sorted(vendors.items(), key=lambda kv: -kv[1])[:6]),
                     "avg_total": round(sum(totals) / len(totals), 2) if totals else None},
        "favorite_overall": {"n": len(all_fav),
                             "win_pct": round(100 * sum(all_fav) / len(all_fav), 1) if all_fav else None},
        "by_season": {str(k): {"n": v[0], "fav_win_pct": round(100 * v[1] / v[0], 1)}
                      for k, v in sorted(by_season.items())},
        "calibration": calib,
        "validation": {
            "gate": "§5 calibration: monotonic + spread>=5pts + n>=30/bucket",
            "verdict": "PASS" if ok else "FAIL",
            "measured": f"rates={rates} spread={spread:.1f} monotonic={monotonic}",
            "note": "FAIL = gate (c) unsatisfiable: BDL opening-odds coverage is "
                    "~4% of games (66 scored). Monotonicity and spread PASS; "
                    "deferred until coverage grows. Per-game deduped method.",
        },
        **stamp(max(matched_dates) if matched_dates else None, "closed", caveat=ODDS_CAVEAT),
    }

if __name__ == "__main__":
    tm = teams_map()
    ctx = standings_ctx()
    docs = {
        "stats.json": build_stats(tm, ctx),
        "leaders.json": build_leaders(),
    }
    if "--odds" in sys.argv:
        docs["odds.json"] = build_odds()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, doc in docs.items():
        (OUT / name).write_text(json.dumps(doc, separators=(",", ":")))
    # each player's own page lists his places on these boards
    page = json.loads((OUT / "players.json").read_text())
    places = defaultdict(dict)
    for cat, rows in docs["leaders.json"]["player"].items():
        for rank, r in enumerate(rows, 1):
            if r["pid"]:
                places[r["pid"]][cat] = {"rank": rank, "value": r["value"]}
    for p in page["players"]:
        p["leaders"] = places.get(p["pid"], {})
    (OUT / "players.json").write_text(json.dumps(page, separators=(",", ":")))
    print(f"baked: {', '.join(docs)} -> {OUT}")
    if "odds.json" in docs:
        print("§5 verdict:", docs["odds.json"]["validation"])
