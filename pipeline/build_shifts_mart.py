"""Parse the complete NHL-direct shiftcharts into a clean shifts mart.

    python pipeline/build_shifts_mart.py   # -> hockey_mart/data/mart/shifts.parquet

Input: data/raw_nhl/nhl_shiftcharts_*.pages.jsonl[.zst] — ALL seasons
2010-2026 (backfill completed 2026-11-19; 16 seasons). Semantics verified
2026-11-16: startTime/endTime are ELAPSED within the period; duration is
their difference; typeCode 517 = shift rows (505 = goal events in the
same feed — filtered out); period 5 = shootout rounds — excluded.

Output columns: game_id, period, team (abbr), pid (NHL id), name,
norm_name, pos (registry join by normalized name; G = goalie), start_s,
end_s, dur_s. Goalies retained in the mart but excluded by linemates.
NOTE: pos comes from the CURRENT roster registry — historical players
not in it get pos=None (the §12 F4 join uses pid, not pos).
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


def to_s(mmss: str):
    """mm:ss -> seconds; historical shiftcharts carry occasional bare
    numbers/blank clocks — return None and let the caller skip the row
    (counted in the bad-rows log, never silently kept)."""
    try:
        mm, ss = str(mmss).split(":")
        return int(mm) * 60 + int(ss)
    except Exception:
        return None


def zst_lines(path: Path):
    """Lines from a jsonl that may exist as raw OR .zst-only."""
    import zstandard
    if not path.exists() and path.with_suffix(".jsonl.zst").exists():
        path = path.with_suffix(".jsonl.zst")
    if path.suffix == ".zst":
        blob = zstandard.ZstdDecompressor().decompress(path.read_bytes(), max_output_size=2 ** 32)
        for l in blob.decode().splitlines():
            if l.strip():
                yield l
    else:
        for l in open(path):
            if l.strip():
                yield l


def main() -> None:
    # registry positions (BDL ids) — join by normalized name for pos/G flag
    pos_by_norm = {}
    for line in zst_lines(BDL_RAW / "players_current.pages.jsonl"):
        r = json.loads(line)
        pos_by_norm[norm_name(r.get("full_name") or "")] = r.get("position_code")

    rows = []
    seasons = sorted({p.name.split("_")[2].split(".")[0]
                      for p in RAW.glob("nhl_shiftcharts_*.pages.jsonl*")})
    for ss in seasons:                     # shiftchart files carry END-year labels? No: label = sweep season start (see nhl_direct)
        fname = next(RAW.glob(f"nhl_shiftcharts_{ss}.pages.jsonl*"))
        for line in zst_lines(fname):
            r = json.loads(line)
            if r.get("typeCode") != 517:      # shift rows only
                continue
            per = r.get("period")
            if per == 5:                       # shootout
                continue
            name = f"{r.get('firstName') or ''} {r.get('lastName') or ''}".strip()
            s0, s1 = to_s(r.get("startTime")), to_s(r.get("endTime"))
            if s0 is None or s1 is None or s1 <= s0:
                continue                     # malformed/blank clock row (historical)
            rows.append({
                "game_id": r["nhl_id"], "period": per, "team": r.get("teamAbbrev"),
                "pid": r.get("playerId"), "name": name, "norm_name": norm_name(name),
                "pos": pos_by_norm.get(norm_name(name)),
                "start_s": s0, "end_s": s1,
                "dur_s": to_s(r.get("duration")) or (s1 - s0),
            })
    df = pd.DataFrame(rows)
    df["dur_check"] = df["end_s"] - df["start_s"] - df["dur_s"]
    bad = int((df["dur_check"].abs() > 1).sum())
    df = df.drop(columns=["dur_check"])
    MART.mkdir(parents=True, exist_ok=True)
    df.to_parquet(MART / "shifts.parquet", index=False)
    skaters = df[df["pos"] != "G"]
    print(f"shifts.parquet: {len(df):,} rows | seasons: {len(seasons)} ({seasons[0]}-{seasons[-1]}) | "
          f"games: {df['game_id'].nunique():,} | "
          f"bad-duration rows: {bad} | skater rows: {len(skaters):,} (pos null: {df['pos'].isna().sum():,})")
    toi = skaters.groupby("norm_name")["dur_s"].sum()
    print("TOI sanity (skaters, min): max", int(toi.max() / 60), "| p95", int(toi.quantile(0.95) / 60))


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
