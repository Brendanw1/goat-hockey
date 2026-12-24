"""Independent checks on the staged player pages. Exits non-zero on a failure."""
import json, sys, re, unicodedata
from pathlib import Path
from collections import Counter
import pandas as pd, numpy as np
R = Path(__file__).resolve().parents[3]; W = R/"hockey_mart/data/export/web"; O = Path(__file__).resolve().parents[1]/"out/web"
old = json.load(open((R/"staged/2026-12-player-pages/backup_before_apply/players.json") if (R/"staged/2026-12-player-pages/backup_before_apply/players.json").exists() else W/"players.json"))["players"]
new = json.load(open(O/"players.json"))["players"]
b = pd.read_parquet(R/"hockey_mart/data/mart/box_player_game.parquet"); b = b[b.nhl_pid.notna()]; b["nhl_pid"] = b.nhl_pid.astype(int)
b25 = b[(b.season == 2025) & (b.toi_s > 0)]
bt = b25.groupby("nhl_pid").agg(toi=("toi_s", "sum"), gp=("game_id", "nunique"), sh=("shifts", "sum"), name=("name", "last"), pos=("pos", "last"), g=("is_goalie", "last"))
ln = lambda s: re.sub("[^a-z]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())
N = {p["nhl_pid"]: p for p in new if p["nhl_pid"]}; bad = 0
def chk(ok, msg):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", msg)
chk(len({p["pid"] for p in new}) == len(new) and all(p["pid"] for p in new), f"every page has its own id ({len(new)})")
chk(set(bt.index) <= set(N), f"every 2025-26 player with ice time has a page ({len(bt)}); missing {[bt.name[i] for i in bt.index if i not in N][:8]}")
j = bt[bt.index.isin(N)].copy(); j["p_toi"] = [N[i]["usage"]["toi_min"] for i in j.index]; j["p_gp"] = [N[i]["usage"]["games"] for i in j.index]; j["p_sh"] = [N[i]["usage"]["shifts"] for i in j.index]
j["d"] = j.p_toi - j.toi/60
sk = j[~j.g.astype(bool)]
chk((sk.d.abs() <= np.maximum(2, .01*sk.toi/60)).mean() >= .99, f"skater minutes within 1% of the boxscore: {(sk.d.abs() <= np.maximum(2,.01*sk.toi/60)).mean():.3f}, worst {sk.d.abs().max():.1f}")
print("   ", sk[sk.d.abs() > np.maximum(2, .01*sk.toi/60)][["name", "toi", "p_toi", "gp", "p_gp"]].head(8).to_string().replace("\n", "\n    "))
print("    goalies beyond 1%:", int((j[j.g.astype(bool)].d.abs() > np.maximum(2, .01*j[j.g.astype(bool)].toi/60)).sum()), "of", int(j.g.sum()))
chk((j.gp == j.p_gp).mean() > .99, f"games match {(j.gp == j.p_gp).mean():.3f}")
print(f"    shifts match exactly, skaters: {(sk.sh == sk.p_sh).mean():.3f}, median gap {(sk.p_sh-sk.sh).median()}")
f = lambda s: "D" if s == "D" else "G" if s == "G" else "F"
nm = b.sort_values("game_id").groupby("nhl_pid").agg(name=("name", "last"), pos=("pos", "last"), g=("is_goalie", "last"))
w = [(p["name"], nm.name[i]) for i, p in N.items() if i in nm.index and (not ln(p["name"]).endswith(ln(re.split(r"[ .-]", nm.name[i])[-1])) )]
chk(not w, f"surname on the page = surname in the boxscore: {w[:10]}")
w = [(p["name"], p["pos"], nm.pos[i]) for i, p in N.items() if i in nm.index and f(p["pos"]) != ("G" if nm.g[i] else f(nm.pos[i]))]
chk(len(w) <= 3, f"position group agrees, exceptions {w}")
op = {p["pid"]: p for p in old if p["pid"]}; np_ = {p["pid"]: p for p in new}
chk(set(op) <= set(np_), f"no old page address lost; lost {[op[i]['name'] for i in set(op)-set(np_)][:9]}")
c = [(p["name"], op[i]["usage"]["toi_min"], p["usage"]["toi_min"]) for i, p in np_.items() if i in op and abs(op[i]["usage"]["toi_min"]-p["usage"]["toi_min"]) > 60]
print("    pages whose minutes moved more than 60:", c[:20], len(c))
print("    Petterssons:", [(p["pid"], p["nhl_pid"], p["pos"], p["usage"]["toi_min"], p.get("impact", {}).get("cf_pct")) for p in new if "Pettersson" in p["name"]])
print("    page id = league id:", [(p["name"], p["pos"]) for p in new if p["pid"] > 8e6])
print("    no league id:", [p["name"] for p in new if not p["nhl_pid"]], "| impact blocks", sum("impact" in p for p in old), "->", sum("impact" in p for p in new))
L = json.load(open(W/"leaders.json")); dead = {e["pid"] for v in L["player"].values() for e in v} - set(np_)
chk(not dead, f"every leaderboard link has a page; dead {dead}")
x = json.load(open(O/"xg.json")); xo = json.load(open(W/"xg.json"))
chk(all(r["pid"] in np_ for k in ("players", "by_ixg", "by_ixg60", "by_finishing") for r in x[k]), "every xG row links")
print("    xg rows", len(xo["players"]), "->", len(x["players"]), "top ixg old/new", [(r["name"], r["ixg"]) for r in xo["by_ixg"][:5]], [(r["name"], r["ixg"]) for r in x["by_ixg"][:5]])
print("    top ixg60 old/new", [(r["name"], r["ixg60"]) for r in xo["by_ixg60"][:6]], [(r["name"], r["ixg60"]) for r in x["by_ixg60"][:6]])
sys.exit(bad > 0)
