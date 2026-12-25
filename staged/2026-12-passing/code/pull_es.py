"""V2: the league's Event Summary sheets for 30 random regular-season games in each season. One request at a time."""
from common import *
import html, re, time, urllib.request
rng = np.random.default_rng(33); rows = []
for y in (2025, 2026):
    g = np.sort(pd.read_parquet(XG / f"data/minutes_game_{y}.parquet", columns=["game_id"]).game_id.unique())
    for i in np.sort(rng.choice(g, 30, replace=False)):
        f = H / f"data/es/{i}.htm"
        if not f.exists():
            u = f"https://www.nhl.com/scores/htmlreports/{y}{y+1}/ES{str(i)[4:]}.HTM"; f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()); time.sleep(1)
        side = 0
        for r in re.findall(r"<tr[^>]*>(.*?)</tr>", f.read_text(errors="ignore"), re.S):
            c = [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", x))).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            if len(c) == 18 and c[1:4] == ["G", "A", "P"]: side += 1
            if len(c) == 25 and c[1] in ("C", "L", "R", "D") and ":" in c[9]:
                s = lambda t: int(t.split(":")[0]) * 60 + int(t.split(":")[1]); rows.append((y, int(i), side, int(c[0]), c[1], c[2], s(c[9]), s(c[12]), s(c[13]), s(c[14])))
d = pd.DataFrame(rows, columns=["season", "game_id", "side", "num", "pos", "name", "toi", "pp", "sh", "ev"]); d.to_parquet(H / "data/es.parquet", index=False); print(d.groupby("season").agg(games=("game_id", "nunique"), rows=("toi", "size"), pp=("pp", "sum"))); print(d.groupby("game_id").size().describe())
