"""2026-27 shift charts for the finished games, same endpoint and pace as nhl_direct.py.
Writes to this staged folder, so the running EDGE pull's receipts are not touched. Resumable."""
import json, time, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parents[1]; REPO = H.parents[1]; OUT = H / "data/shiftcharts_2026.jsonl"
ids = [json.loads(l)["nhl_id"] for l in open(REPO / "hockey_mart/data/raw_nhl/season_games_2026.pages.jsonl")]
have = {json.loads(l)["game"] for l in open(OUT)} if OUT.exists() else set()
with open(OUT, "a") as f:
    for n, g in enumerate(i for i in ids if i not in have):
        for k in range(3):
            time.sleep(1.2)
            try:
                r = urllib.request.Request(f"https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId={g}", headers={"User-Agent": "Mozilla/5.0"})
                d = json.load(urllib.request.urlopen(r, timeout=30))["data"]; break
            except Exception as e:
                print(g, e, flush=True); time.sleep(5 * (k + 1)); d = None
        if d is None: continue
        f.write(json.dumps({"game": g, "rows": [[s["playerId"], s["teamAbbrev"], s["period"], s["startTime"], s["endTime"], s["typeCode"]] for s in d]}) + "\n"); f.flush()
        if n % 50 == 0: print(n, g, len(d), flush=True)
print("done")
