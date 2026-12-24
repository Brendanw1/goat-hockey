"""Shared paths and readers for the §31 work."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; MART = R / "hockey_mart/data/mart"
sys.path.insert(0, str(R / "staged/2026-12-season-fix/code"))

def to_s(x):
    try: m, s = str(x).split(":"); return int(m) * 60 + int(s)
    except ValueError: return None

def shifts(season):
    """Shift rows for one season: the finished mart, or this season's league charts."""
    if season <= 2025:
        return pd.read_parquet(MART / "shifts.parquet", columns=["game_id", "period", "team", "pid", "start_s", "end_s"],
                               filters=[("game_id", ">=", season * 1_000_000), ("game_id", "<", (season + 1) * 1_000_000)]).dropna().astype({"pid": int})
    rows, web = [], H / "data/shiftcharts_2026_html.jsonl"   # HTML reports fill the charts the feed left empty
    lines = [*open(H / "data/shiftcharts_2026.jsonl"), *(open(web) if web.exists() else [])]
    for l in lines:
        g = json.loads(l)
        for pid, team, per, a, b, code in g["rows"]:
            a, b = to_s(a), to_s(b)
            if code == 517 and per != 5 and a is not None and b is not None and b > a: rows.append((g["game"], per, team, pid, a, b))
    return pd.DataFrame(rows, columns=["game_id", "period", "team", "pid", "start_s", "end_s"])
