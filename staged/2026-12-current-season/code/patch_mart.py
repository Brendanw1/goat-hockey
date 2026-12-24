from pathlib import Path
f = Path("pipeline/build_games_mart.py"); s = f.read_text()
s = s.replace('''- tie (period > 3, equal score): 1 pt each — only possible <= 2004.
"""''', '''- tie (period > 3, equal score): 1 pt each — only possible <= 2004.

Finished seasons come from the BDL spine (frozen 2026-11-15). Any later season,
and the one in progress, comes from the league's box scores (§30): same columns,
league game ids, BDL team ids matched on the club's three letters.
"""''')
s = s.replace('''OUT = MART / "mart"

''', '''RAW_NHL = MART / "raw_nhl"
OUT = MART / "mart"
LEAGUE_FROM = 2026   # first season read from the league's box scores


def league_games(season: int) -> pd.DataFrame:
    """One season of finished games from the league box scores, in spine form."""
    ids = {t["tricode"]: t["id"] for t in
           (json.loads(x) for x in raw_lines(RAW / "teams.pages.jsonl"))}
    rows = []
    for line in raw_lines(RAW_NHL / f"boxscores_{season}.pages.jsonl"):
        g = json.loads(line)
        if g.get("gameType") not in (2, 3):
            continue
        last = g["periodDescriptor"]
        home, away = g["homeTeam"], g["awayTeam"]
        rows.append({
            "id": int(g.get("nhl_id") or g["id"]), "season": season,
            "game_date": g["gameDate"], "start_time_utc": g["startTimeUTC"],
            "home_team": ids[home["abbrev"]], "away_team": ids[away["abbrev"]],
            "home_sog": home["sog"], "away_sog": away["sog"],
            "home_score": home["score"], "away_score": away["score"],
            # spine convention: 5 marks a regular-season shootout
            "period": float(5 if last["periodType"] == "SO" else last["number"]),
            "postseason": g["gameType"] == 3, "status_state": "final",
        })
    return pd.DataFrame(rows).drop_duplicates("id")

''')
s = s.replace('''    df["game_date"] = pd.to_datetime(df["game_date"])
''', '''    league = [league_games(int(f.name.split("_")[1].split(".")[0]))
              for f in raw_each(RAW_NHL, "boxscores_*.pages.jsonl")
              if int(f.name.split("_")[1].split(".")[0]) >= LEAGUE_FROM]
    df = pd.concat([df[df["season"] < LEAGUE_FROM], *league], ignore_index=True)
    df["game_date"] = pd.to_datetime(df["game_date"].astype(str).str[:10])
''')
f.write_text(s)
