"""Shared paths for §32 and §33. Readers and shift rules come from the §31 folder, unchanged."""
import json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; MART = R / "hockey_mart/data/mart"; XG = R / "staged/2026-12-xg-refit"
EXT = R / "hockey_mart/data/external/fastRhockey-nhl-v2"
sys.path.insert(0, str(R / "staged/2026-12-season-fix/code"))
import importlib.util
_s = importlib.util.spec_from_file_location("xgcommon", XG / "code/common.py"); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
shifts = _m.shifts
raw = lambda y: (XG / "data" if y == 2026 else EXT) / f"play_by_play_{y+1}.parquet"
SIDES = {s: [f"{s}_on_{i}_id" for i in range(1, 8)] for s in ("home", "away")}
def box(cols, **k): return pd.read_parquet(MART / "box_player_game.parquet", columns=[*dict.fromkeys(["season", "game_id", *cols])], **k)
