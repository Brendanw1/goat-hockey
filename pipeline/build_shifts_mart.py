"""Parse the complete NHL-direct shiftcharts into a clean shifts mart.

    python pipeline/build_shifts_mart.py   # -> hockey_mart/data/mart/shifts.parquet

Input: data/raw_nhl/nhl_shiftcharts_2025.pages.jsonl (complete 2025-26
season + playoffs, 1.06M rows). Semantics verified 2026-11-16:
startTime/endTime are ELAPSED within the period; duration is their
difference; typeCode 517 = shift rows (505 = goal events in the same feed
— filtered out); period 5 = shootout rounds — excluded from usage math.

Output columns: game_id, period, team (abbr), pid (NHL id), name,
norm_name, pos (registry join by normalized name; G = goalie), start_s,
end_s, dur_s. Goalies retained in the mart but excluded by linemates.
"""

import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "hockey_mart" / "data" / "raw_nhl"
BDL_RAW = ROOT / "hockey_mart" / "data" / "raw"
MART = ROOT / "hockey_mart" / "data" / "mart"


def norm_name(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.lower().replace(".", "").replace("-", " ").split())


def to_s(mmss: str) -> int:
    mm, ss = mmss.split(":")
    return int(mm) * 60 + int(ss)


def main() -> None:
    # registry positions (BDL ids) — join by normalized name for pos/G flag
    pos_by_norm = {}
    for line in open(BDL_RAW / "players_current.pages.jsonl"):
        r = json.loads(line)
        pos_by_norm[norm_name(r.get("full_name") or "")] = r.get("position_code")

    rows = []
    for line in open(RAW / "nhl_shiftcharts_2025.pages.jsonl"):
        r = json.loads(line)
        if r.get("typeCode") != 517:      # shift rows only
            continue
        per = r.get("period")
        if per == 5:                       # shootout
            continue
        name = f"{r.get('firstName') or ''} {r.get('lastName') or ''}".strip()
        rows.append({
            "game_id": r["nhl_id"], "period": per, "team": r.get("teamAbbrev"),
            "pid": r.get("playerId"), "name": name, "norm_name": norm_name(name),
            "pos": pos_by_norm.get(norm_name(name)),
            "start_s": to_s(r["startTime"]), "end_s": to_s(r["endTime"]),
            "dur_s": to_s(r["duration"]),
        })
    df = pd.DataFrame(rows)
    df["dur_check"] = df["end_s"] - df["start_s"] - df["dur_s"]
    bad = int((df["dur_check"].abs() > 1).sum())
    df = df.drop(columns=["dur_check"])
    MART.mkdir(parents=True, exist_ok=True)
    df.to_parquet(MART / "shifts.parquet", index=False)
    skaters = df[df["pos"] != "G"]
    print(f"shifts.parquet: {len(df):,} rows | games: {df['game_id'].nunique():,} | "
          f"bad-duration rows: {bad} | skater rows: {len(skaters):,} ({df['pos'].value_counts().to_dict()})")
    toi = skaters.groupby("norm_name")["dur_s"].sum()
    print("TOI sanity (skaters, min): max", int(toi.max() / 60), "| p95", int(toi.quantile(0.95) / 60))


if __name__ == "__main__":
    main()
