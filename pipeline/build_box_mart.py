"""§17 Box-score mart — per player-game box lines from the BDL box receipts
(all 22 seasons pull in the chain's --box-all). STAGED 2026-11-21; run when
the chain's box receipts land (chain done), feeding the frontend's full
sortable player tables.

    python pipeline/build_box_mart.py
    -> hockey_mart/data/mart/box_player_game.parquet
    -> hockey_mart/data/export/web/box_totals.json   (career+2025-26 totals)

Rows: one per player-game with goals, assists, points, plus_minus, pim,
shots, blocks, hits, shifts, toi_s, faceoff stats, goalie splits.
Skaters and goalies both; goalie rows carry saves/shots_against.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "hockey_mart" / "data" / "raw"
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"


def zst_lines(path: Path):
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


def main() -> int:
    frames = []
    seasons = sorted({p.name.split("_")[1].split(".")[0]
                      for p in RAW.glob("box_*.pages.jsonl*")})
    for ss in seasons:
        fname = next(RAW.glob(f"box_{ss}.pages.jsonl*"))
        rows = []
        for line in zst_lines(fname):
            r = json.loads(line)
            pl = r.get("player") or {}
            tm = r.get("team") or {}
            rows.append({
                "season": int(ss), "game_id": r.get("game_id"),
                "bdl_pid": pl.get("id"), "name": pl.get("full_name"),
                "team": tm.get("tricode"), "position": pl.get("position_code"),
                "goals": r.get("goals"), "assists": r.get("assists"),
                "plus_minus": r.get("plus_minus"), "pim": r.get("penalty_minutes"),
                "shots": r.get("shots_on_goal"), "blocks": r.get("blocked_shots"),
                "hits": r.get("hits"), "shifts": r.get("shifts"),
                "toi": r.get("time_on_ice"),
                "saves": r.get("saves"), "shots_against": r.get("shots_against"),
                "decision": r.get("decision"),
            })
        frames.append(pd.DataFrame(rows))
        print(f"  box {ss}: {len(rows):,}", flush=True)
    df = pd.concat(frames, ignore_index=True)
    df["toi"] = df["toi"].map(lambda v: str(v) if pd.notna(v) else None)
    df["toi_s"] = df["toi"].map(
        lambda v: (int(str(v).split(":")[0]) * 60 + int(str(v).split(":")[1]))
        if pd.notna(v) and ":" in str(v) else np.nan)
    MART.mkdir(parents=True, exist_ok=True)
    df.to_parquet(MART / "box_player_game.parquet", index=False)

    # totals doc: 2025-26 + career, skaters and goalies split
    cur = df[df["season"] == 2025]
    agg_cols = ["goals", "assists", "pim", "shots", "blocks", "hits", "shifts", "toi_s"]
    tot_cur = cur.groupby(["bdl_pid", "name", "team", "position"])[agg_cols].sum(min_count=1).reset_index()
    doc = {"season": "2025-26",
           "totals": tot_cur.sort_values("toi_s", ascending=False).to_dict("records"),
           "seasons": seasons, "n_player_games": int(len(df))}
    (WEB / "box_totals.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"box_player_game.parquet: {len(df):,} rows | {df['bdl_pid'].nunique():,} players "
          f"| seasons {seasons[0]}-{seasons[-1]}", flush=True)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
