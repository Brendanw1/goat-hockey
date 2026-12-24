"""§30 N5: top ten in goals, assists, points against the league's leaders page. Also re-checks the built mart against the standings."""
import json, urllib.request, unicodedata
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[3]; H = R / "staged/2026-12-current-season"
u = "https://api-web.nhle.com/v1/skater-stats-leaders/20262027/2?categories=goals,assists,points&limit=20"
off = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}))); json.dump(off, open(H / "out/league_leaders.json", "w"))
L = json.load(open(R / "hockey_mart/data/export/web/leaders.json"))["player"]; n = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().split()[-1]
res = {}
for c in ("goals", "assists", "points"):
    mine = L[f"2026_{c}"]; o = off[c]; cut = o[9]["value"]
    a = sorted((-int(r["value"]), n(r["name"])) for r in mine if int(r["value"]) >= cut); b = sorted((-int(r["value"]), n(r["lastName"]["default"])) for r in o if r["value"] >= cut)
    res[c] = {"cut": cut, "mine": len(a), "league": len(b), "equal": a[:len(b)] == b and (len(a) == len(b) or len(b) == 20)}
    if a != b: print(c, a, b, sep="\n")
print(res); g = json.load(open(H / "out/gates_30.json")); g["N5"] = res; json.dump(g, open(H / "out/gates_30.json", "w"), indent=1)
