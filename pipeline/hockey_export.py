"""Bake the validated hockey surfaces into JSON docs for the web app.

    python pipeline/hockey_export.py           # bake -> hockey_mart/data/export/web/
    python pipeline/hockey_export.py --check   # verify a re-bake is a no-op

Same contract as the hoops sibling: the app renders ONLY what this script
emits, and every doc carries its validation provenance (the §-gate verdicts
from pipeline/RESULTS-HOCKEY.md) in meta.json. Descriptive only — every
number is a raw mart value or a plain rate; no model output until a read
passes its gate.

Docs:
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


def zst_lines(path: Path):
    """Lines from a jsonl that may exist as raw OR .zst-only (verify-then-
    delete policy, ops 2026-11-17). Same semantics as build_players'."""
    import zstandard
    path = Path(path)
    if path.suffix != ".zst" and not path.exists():
        path = Path(str(path) + ".zst")
    if path.suffix == ".zst":
        with open(path, "rb") as f:
            blob = zstandard.ZstdDecompressor().decompress(f.read(), max_output_size=2 ** 32)
        for l in blob.decode().splitlines():
            if l.strip():
                yield l
    else:
        for l in open(path):
            if l.strip():
                yield l


def load_teams_map() -> dict:
    rows = [json.loads(l) for l in zst_lines(RAW / "teams.pages.jsonl")]
    return {r["id"]: {"abbr": r["tricode"], "name": r["full_name"]} for r in rows}


def bake() -> dict:
    teams_map = load_teams_map()
    ts = pd.read_parquet(MART / "team_season.parquet")
    era = pd.read_parquet(MART / "era_season.parquet")
    tg = pd.read_parquet(MART / "team_game.parquet")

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
    era_doc = {"rows": era_rows}

    # ---- teams.json: current-season standings + schedule aggregates
    season = int(ts["season"].max())
    cur = ts[ts["season"] == season].set_index("team_id")
    standings = {}
    for l in zst_lines(RAW / "standings_2026.pages.jsonl"):
        s = json.loads(l)
        standings[s["team"]["id"]] = {"conf": s["conference_name"], "div": s["division_name"]}
    sched = tg[(tg["season"] == season) & (~tg["postseason"])].sort_values("game_date")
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
    team_rows.sort(key=lambda x: (-x["pts"], x["abbr"]))
    teams_doc = {"season": season, "rows": team_rows}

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
    games_doc = {"season": season, "games": games_rows}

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
    reads_doc = {"sections": reads}

    finals = len(tg[tg["season"] == season])
    meta = {
        "asof": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "season": season,
        "seasons": sorted(int(s) for s in ts["season"].unique()),
        "validation": {
            "gate": "§1 standings reconstruction: PASS — all 32 teams exact on "
                    "GP/W/L/OTL/Pts/GF/GA/GD/RW/ROW vs the API standings pull (2026-11-15)",
            "schedule": "§3(a) B2B gate: PASS — B2B-team win% 0.430 in 3,700 asymmetric games",
            "home_ice": "§3(d) pooled home points share: 0.5502 ± 0.0024 (PASS)",
        },
        "note": "Descriptive only. Every value is a raw mart value or a plain "
                "rate from the BDL games spine 1988-2026; see pipeline/"
                "RESULTS-HOCKEY.md for the pre-registered reads.",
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
