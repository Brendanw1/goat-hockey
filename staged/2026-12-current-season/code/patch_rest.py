from pathlib import Path
def sub(path, pairs):
    f = Path(path); s = f.read_text()
    for a, b in pairs:
        assert s.count(a) == 1, (path, s.count(a), a[:70]); s = s.replace(a, b)
    f.write_text(s)

sub("pipeline/build_games_mart.py", [('''

def load_games() -> pd.DataFrame:''', '''

def league_periods(season: int) -> pd.DataFrame:
    """Goals and shots by regulation period, one row per team, game and period,
    from the league's per-game stats (hockey_mart/pull_game_stats.py)."""
    games = league_games(season)
    games = games[~games["postseason"]].set_index("id")
    rows = []
    for line in raw_lines(RAW_NHL / f"game_stats_{season}.pages.jsonl"):
        r = json.loads(line)
        if r["nhl_id"] not in games.index:
            continue
        g = games.loc[r["nhl_id"]]
        shots = {p[0]: p[2:] for p in r["shots"]}
        for number, _, home, away in r["goals"]:
            if number <= 3:
                sh = shots.get(number, [None, None])
                rows += [{"game_id": r["nhl_id"], "season": season, "period": number,
                          "team_id": int(t), "goals": n, "sog": s}
                         for t, n, s in ((g["home_team"], home, sh[0]),
                                         (g["away_team"], away, sh[1]))]
    return pd.DataFrame(rows)


def load_games() -> pd.DataFrame:''')])

sub("pipeline/build_era_analytics.py", [
    ('''        home_gpg=("gf", "mean"),          # home goals/game; total = 2x
''', '''        gpg=("total", "mean"),            # both teams; was home goals x 2, which ran high
'''),
    ('''    games["home_won"] = games["gf"] > games["ga"]
''', '''    games["home_won"] = games["gf"] > games["ga"]
    games["total"] = games["gf"] + games["ga"]
'''),
    ('''    era["gpg"] = era.pop("home_gpg") * 2
''', '')])

sub("pipeline/build_periods.py", [
    ('''from rawio import lines as raw_lines  # noqa: E402
''', '''from rawio import lines as raw_lines  # noqa: E402
from build_games_mart import LEAGUE_FROM, league_periods  # noqa: E402
'''),
    ('''    return pd.DataFrame(rows)


def main() -> int:
    seasons = receipt_ok_seasons()
''', '''    df = pd.DataFrame(rows)
    # the season in progress: league game stats, not the pull that stopped on 11-14
    names = df.drop_duplicates("team_id", keep="last").set_index("team_id")["team"]
    live = league_periods(LEAGUE_FROM)
    live["team"] = live["team_id"].map(names)
    return pd.concat([df[df["season"] < LEAGUE_FROM], live], ignore_index=True)


def main() -> int:
    seasons = sorted({*receipt_ok_seasons(), LEAGUE_FROM})
''')])

sub("pipeline/build_stats.py", [
    ('''"""Build the stats surfaces: team statistics with splits, player/team
leaderboards, and the §5 odds calibration.

    python pipeline/build_stats.py     # writes data/export/web/{stats,leaders,odds}.json
''', '''"""Build the stats surfaces: team statistics with splits, player/team
leaderboards, and the §5 odds calibration.

    python pipeline/build_stats.py          # writes data/export/web/{stats,leaders}.json
    python pipeline/build_stats.py --odds   # also odds.json, a closed study (§5) keyed on
                                            # BDL game ids; the odds feed ended 2026-11-21

Since §30 the season in progress is read from the league's files, so this runs nightly.
'''),
    ('''SEASON = 2026

''', '''SEASON = LEAGUE_FROM
RAW_NHL = MART / "raw_nhl"
GAA_GAMES = 25   # the league's floor for a full season's GAA table, scaled by games played

'''),
    ('''from rawio import each_file as raw_each, lines as raw_lines  # noqa: E402
''', '''from rawio import each_file as raw_each, lines as raw_lines  # noqa: E402
from build_games_mart import LEAGUE_FROM, league_games, league_periods  # noqa: E402
'''),
    ('''    import sqlite3
    con = sqlite3.connect(STATE)
    ok = {int(k.split("_")[-1]) for (k,) in con.execute(
        "SELECT key FROM receipts WHERE step='team_periods' AND status='ok'")}
    con.close()
    prow = []
    if SEASON in ok:
        for line in raw_lines(RAW / f"team_periods_{SEASON}.pages.jsonl"):
            r = json.loads(line)
            if r["period_type"] == "REG" and r["period"] <= 3:
                prow.append({"game_id": r["game_id"], "period": r["period"],
                             "team_id": r["team"]["id"], "goals": r["goals"]})
    pdf = pd.DataFrame(prow)
''', '''    pdf = league_periods(SEASON)
'''),
    ('''            l = int((d["gf"] < d["ga"]).sum())
''', '''            # regulation losses only: an overtime loss belongs in otl, not in both
            l = int(((d["gf"] < d["ga"]) & (d["period"] <= 3)).sum())
'''),
    ('''        g = reg[reg["team_id"] == tid].sort_values("game_date")
''', '''        g = reg[reg["team_id"] == tid].sort_values(["game_date", "id"])
'''),
    ('''            res = (g["gf"] > g["ga"]).tolist()
''', '''            res = ["W" if f > a else "OT" if p > 3 else "L"
                   for f, a, p in zip(g["gf"], g["ga"], g["period"])]
'''),
    ('''            streak = {"type": "W" if cur_res else "L", "n": n}
''', '''            streak = {"type": cur_res, "n": n}
'''),
    ('''    return {"season": SEASON, "teams": rows}
''', '''    return {"season": SEASON, "through": str(reg["game_date"].max())[:10], "teams": rows}
'''),
    ('''    odds_docs = ''' if False else '''        "leaders.json": build_leaders(player_team_map()),
        "odds.json": build_odds(),
    }
''', '''        "leaders.json": build_leaders(),
    }
    if "--odds" in sys.argv:
        docs["odds.json"] = build_odds()
'''),
    ('''    print("§5 verdict:", docs["odds.json"]["validation"])
''', '''    if "odds.json" in docs:
        print("§5 verdict:", docs["odds.json"]["validation"])
'''),
])
f = Path("pipeline/build_stats.py"); s = f.read_text(); a = s.index("def player_team_map()"); b = s.index("def build_odds()")
s = s[:a] + '''def build_leaders() -> dict:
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
        solo = box[box["is_goalie"] & (box["toi_s"] > 0)].groupby(["game_id", "side"])["nhl_pid"]\\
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
    return {"player": players, "team": teams, "through": through,
            "gaa_floor": GAA_GAMES}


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


''' + s[b:]
s = s.replace("import re\n", "") if "re." not in s.replace("pd.re", "").replace("raw_re","") else s
f.write_text(s)

sub("pipeline/hockey_export.py", [
    ('''        "season": season,
        "seasons": sorted''', '''        "season": season,
        "through": str(sched["game_date"].max())[:10],
        "seasons": sorted'''),
    ('''                    "GP/W/L/OTL/Pts/GF/GA/GD/RW/ROW vs the API standings pull (2026-11-15)",
''', '''                    "GP/W/L/OTL/Pts/GF/GA/GD/RW/ROW vs the API standings pull (2026-11-15); "
                    "§30 repeats it vs the league's own table (2026-12-24)",
'''),
    ('''    teams_doc = {"season": season, "rows": team_rows}''', '''    teams_doc = {"season": season, "through": str(sched["game_date"].max())[:10], "rows": team_rows}'''),
    ('''"rate from the BDL games spine 1988-2026; see pipeline/"''', '''"rate from game results 1988-2026 (league files from 2026-27 on); see pipeline/"'''),
])
