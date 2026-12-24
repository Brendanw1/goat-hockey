"""Shift charts from the league's HTML time-on-ice reports, for games whose chart is empty in the JSON feed.
    python pull_html_shifts.py check N   # parse N games that have both, compare
    python pull_html_shifts.py           # fill every empty game -> data/shiftcharts_2026_html.jsonl"""
import html, json, re, sys, time, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; OUT = H / "data/shiftcharts_2026_html.jsonl"
js = {json.loads(l)["game"]: json.loads(l)["rows"] for l in open(H / "data/shiftcharts_2026.jsonl")}
box = {}
for l in open(R / "hockey_mart/data/raw_nhl/boxscores_2026.pages.jsonl"):
    g = json.loads(l); gid = int(g.get("nhl_id") or g["id"])
    box[gid] = {s: (g[s]["abbrev"], {p["sweaterNumber"]: p["playerId"] for grp in ("forwards", "defense", "goalies") for p in g["playerByGameStats"][s][grp]}) for s in ("homeTeam", "awayTeam")}
CELL = re.compile(r"<td([^>]*)>(.*?)</td>", re.S | re.I); T = re.compile(r"^(\d+:\d\d)\s*/")
def parse(gid):
    rows, lost = [], []
    for side, code in (("homeTeam", "TH"), ("awayTeam", "TV")):
        time.sleep(1.2)
        u = f"https://www.nhl.com/scores/htmlreports/20262027/{code}{gid % 1_000_000:06d}.HTM"
        t = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("latin-1")
        team, num = box[gid][side]; pid = None
        for tr in re.split(r"<tr", t, flags=re.I):
            c = [(k or "", html.unescape(re.sub(r"<[^>]+>", " ", v)).strip()) for k, v in CELL.findall(tr)]
            hd = [v for k, v in c if "playerHeading" in k]
            if hd:
                n = int(hd[0].split()[0]); pid = num.get(n)
                if pid is None: lost.append((gid, team, hd[0]))
                continue
            v = [x for _, x in c]
            if pid and len(v) >= 5 and v[0].isdigit() and T.match(v[2]) and T.match(v[3]):
                per = {"OT": 4, "SO": 5}.get(v[1]) or int(v[1])
                rows.append([pid, team, per, T.match(v[2])[1], T.match(v[3])[1], 517])
    return rows, lost
if sys.argv[1:2] == ["check"]:
    good = [g for g, r in js.items() if len(r) > 500][::max(1, len(js) // int(sys.argv[2]))][:int(sys.argv[2])]
    for g in good:
        a, lost = parse(g); f = lambda rs: {tuple(x[:5]) for x in rs if x[5] == 517 and x[2] != 5 and x[3] != x[4]}
        pad = lambda rs: {(p, t, q, s.zfill(5), e.zfill(5)) for p, t, q, s, e in f(rs)}
        A, B = pad(a), pad(js[g]); print(g, "html", len(A), "json", len(B), "same", len(A & B), "only html", len(A - B), "only json", len(B - A), "unmatched names", lost, sorted(A - B)[:2], sorted(B - A)[:2])
else:
    have = {json.loads(l)["game"] for l in open(OUT)} if OUT.exists() else set()
    todo = [g for g, r in js.items() if len(r) < 500 and g not in have]; print("empty games", len(todo))
    with open(OUT, "a") as f:
        for g in todo:
            r, lost = parse(g); f.write(json.dumps({"game": g, "rows": r}) + "\n"); f.flush()
            if lost or len(r) < 500: print(g, len(r), lost)
    print("done")
