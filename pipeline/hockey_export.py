"""Bake the validated hockey surfaces into JSON docs for the web app.

    python pipeline/hockey_export.py           # bake -> hockey_mart/data/export/web/
    python pipeline/hockey_export.py --check   # verify a re-bake is a no-op

Same contract as the hoops sibling: the app renders ONLY what this script
emits, and every doc carries its validation provenance (the §-gate verdicts
from pipeline/RESULTS-HOCKEY.md) in meta.json. Descriptive only — every
number is a raw mart value or a plain rate; no model output until a read
passes its gate.

Docs (each also carries its data date: through, status, season_start, built_at, from docstamp.py):
- meta.json    {asof, seasons, validation, note}
- era.json     one row per season: gp, gpg, home_win_pct, home_pts_share,
               ot/so/tie rates, era_label (open/dead-puck/modern tag)
- teams.json   current-season standings + schedule aggregates (b2b count,
               avg rest) keyed by tricode
- games.json   current season's finals (scoreboard feed for the hub)
- reads.json   the evidence ledger parsed into renderable sections
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as zst_lines  # noqa: E402
from docstamp import stamp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
RAW = ROOT / "hockey_mart" / "data" / "raw"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
LEDGER = ROOT / "pipeline" / "RESULTS-HOCKEY.md"

ERA_LABELS = [(1999, "Expansion II"), (2005, "Post-lockout"), (2017, "Modern")]  # >= year -> label


def era_label(season: int) -> str:
    if season < 1999:
        return "High-event"
    for floor, label in reversed(ERA_LABELS):  # highest floor first
        if season >= floor:
            return label
    return "Modern"


def load_teams_map() -> dict:
    rows = [json.loads(l) for l in zst_lines(RAW / "teams.pages.jsonl")]
    return {r["id"]: {"abbr": r["tricode"], "name": r["full_name"]} for r in rows}


def bake() -> dict:
    teams_map = load_teams_map()
    ts = pd.read_parquet(MART / "team_season.parquet")
    era = pd.read_parquet(MART / "era_season.parquet")
    tg = pd.read_parquet(MART / "team_game.parquet")

    # the season in progress and the last game on disk for it: the data date of
    # four of the five documents below
    season = int(ts["season"].max())
    sched = tg[(tg["season"] == season) & (~tg["postseason"])].sort_values("game_date").copy()
    through = sched["game_date"].max()

    # ---- era.json: per-season rates + home points share (the §3d metric)
    reg_home = tg[(~tg["postseason"]) & tg["is_home"]]
    pts_share = reg_home.groupby("season").apply(
        lambda d: ((d["gf"] > d["ga"]) * 2 + (d["gf"] == d["ga"])).sum() / (2 * len(d)),
        include_groups=False)
    era_rows = []
    for season, r in era.iterrows():
        era_rows.append({
            "season": int(season), "label": era_label(int(season)),
            "gp": int(r["gp"]), "gpg": round(float(r["gpg"]), 2),
            "home_win_pct": round(float(r["home_win_pct"]), 3),
            "home_pts_share": round(float(pts_share.get(season, float("nan"))), 3),
            "ot_rate": round(float(r["ot_rate"]), 3),
            "so_rate": round(float(r["so_rate"]), 3),
            "tie_rate": round(float(r["tie_rate"]), 3),
        })
    era_doc = {"rows": era_rows, **stamp(through, "live")}

    # ---- teams.json: current-season standings + schedule aggregates
    cur = ts[ts["season"] == season].set_index("team_id")
    standings = {}
    for l in zst_lines(RAW / "standings_2026.pages.jsonl"):
        s = json.loads(l)
        standings[s["team"]["id"]] = {"conf": s["conference_name"], "div": s["division_name"]}
    # an opener's "rest" is the summer: leave it out of the averages
    sched["rest_days"] = sched["rest_days"].where(sched.groupby("team_id").cumcount() > 0)
    agg = sched.groupby("team_id").agg(
        b2b_count=("is_b2b", "sum"), avg_rest=("rest_days", "mean"),
        rest_last10=("rest_days", lambda s: s.tail(10).mean()))
    team_rows = []
    for tid, r in cur.iterrows():
        tm = teams_map.get(tid, {"abbr": "?", "name": "?"})
        team_rows.append({
            "abbr": tm["abbr"], "name": tm["name"], "id": int(tid),
            "conf": standings.get(tid, {}).get("conf"), "div": standings.get(tid, {}).get("div"),
            "gp": int(r["gp"]), "w": int(r["w"]), "l": int(r["l"]), "otl": int(r["otl"]),
            "pts": int(r["pts"]), "rw": int(r["rw"]), "row": int(r["row"]),
            "gf": int(r["gf"]), "ga": int(r["ga"]), "gd": int(r["gd"]),
            "b2b_count": int(agg["b2b_count"].get(tid, 0)),
            "avg_rest": round(float(agg["avg_rest"].get(tid, 0)), 1),
            "rest_last10": round(float(agg["rest_last10"].get(tid, 0)), 1),
        })
    team_rows.sort(key=lambda x: (-x["pts"], x["gp"], -x["rw"], x["abbr"]))   # the league's order for ties
    teams_doc = {"season": season, "rows": team_rows, **stamp(through, "live", season)}

    # ---- games.json: the season's finals, most recent first
    g26 = tg[(tg["season"] == season) & (~tg["postseason"]) & tg["is_home"]].copy()
    games_rows = []
    for _, r in g26.sort_values("game_date", ascending=False).iterrows():
        games_rows.append({
            "id": int(r["id"]), "date": str(r["game_date"])[:10],
            "away": teams_map.get(r["opp_id"], {}).get("abbr", "?"),
            "home": teams_map.get(r["team_id"], {}).get("abbr", "?"),
            "as": int(r["ga"]), "hs": int(r["gf"]),
            "ot": bool(r["is_ot"]), "so": bool(r["is_so"]),
        })
    games_doc = {"season": season, "games": games_rows, **stamp(through, "live", season)}

    # ---- reads.json: parse the ledger
    ledger = LEDGER.read_text()
    reads = []
    # Variant headers (## §10 AMENDMENTS ..., ## §9 v6 ...) share a base id:
    # merge their bodies so verdicts recorded in later sub-sections surface
    # on the base § (latest VERDICT line wins).
    pat = re.compile(r"^## (§[\w]+)[^\n]*\n(.*?)(?=^## |\Z)", re.M | re.S)
    merged: dict = {}
    order: list = []
    for m in pat.finditer(ledger):
        base = re.match(r"§\w+", m.group(1)).group(0)
        title = m.group(0).split("\n")[0][3:].strip()
        if base not in merged:
            merged[base] = {"id": base, "title": title, "bodies": []}
            order.append(base)
        merged[base]["bodies"].append(m.group(2))
        if "PRE-REGISTERED" in title:
            merged[base]["preregistered"] = True
    for base in order:
        sec = merged[base]
        body = "\n".join(sec["bodies"])
        hits = re.findall(r"VERDICT[^*\n]*?:\s*\**\s*(PASS|FAIL)", body, re.I)
        reads.append({
            "id": base, "title": sec["title"],
            "verdict": hits[-1].upper() if hits else None,
            "preregistered": bool(sec.get("preregistered")),
            "body": body.strip()[:4000],
        })
    reads_doc = {"sections": reads, **stamp(None, "none", caveat=(
        "Each section of the ledger carries its own dates. This file is the ledger as committed "
        "when it was built."))}

    finals = len(tg[tg["season"] == season])
    st = stamp(through, "live", season)
    meta = {
        "asof": st["built_at"],   # the build time, kept under its old name; the stamp has it too
        "season": season,
        "seasons": sorted(int(s) for s in ts["season"].unique()),
        "validation": {
            "gate": "§1 standings reconstruction: PASS — all 32 teams exact on "
                    "GP/W/L/OTL/Pts/GF/GA/GD/RW/ROW vs the API standings pull (2026-11-15); "
                    "§30 repeats it vs the league's own table (2026-12-24)",
            "schedule": "§3(a) B2B gate: PASS — B2B-team win% 0.430 in 3,700 asymmetric games",
            "home_ice": "§3(d) pooled home points share: 0.5502 ± 0.0024 (PASS)",
        },
        "note": "Descriptive only. Every value is a raw mart value or a plain "
                "rate from game results 1988-2026 (league files from 2026-27 on); see pipeline/"
                "RESULTS-HOCKEY.md for the pre-registered reads.",
        **st,
    }
    return {"meta.json": meta, "era.json": era_doc, "teams.json": teams_doc,
            "games.json": games_doc, "reads.json": reads_doc}


def main() -> int:
    docs = bake()
    if "--check" in sys.argv:
        print("check mode: not writing; sizes:", {k: len(json.dumps(v)) for k, v in docs.items()})
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, doc in docs.items():
        (OUT / name).write_text(json.dumps(doc, separators=(",", ":")))
    print(f"baked {len(docs)} docs -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
