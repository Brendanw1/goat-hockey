"""Run the staged builders against live inputs, writing only to ../out/web."""
import shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "pipeline")]
import rawio  # noqa: F401
WEB = ROOT / "hockey_mart/data/export/web"; OUT = HERE.parent / "out/web"; OUT.mkdir(parents=True, exist_ok=True)
MART = ROOT / "hockey_mart/data/mart"
import build_id_map as I, build_players as P, build_linemates as L, build_xg_surface as X  # noqa: E402
for m in (I, P, L, X):
    assert Path(m.__file__).parent == HERE, m.__file__
    m.ROOT = ROOT
I.MART = P.MART = MART; I.NHL_RAW = P.RAW = ROOT / "hockey_mart/data/raw_nhl"; I.BDL_RAW = P.BDL_RAW = ROOT / "hockey_mart/data/raw"
I.WEB = P.OUT = L.OUT = X.WEB = OUT; I.MAP = OUT.parent / "id_map.parquet"; X.MART = MART
for a in ("MART", "RAW", "NHL_RAW", "BDL_RAW", "EXT"):
    if hasattr(L, a): setattr(L, a, Path(str(getattr(L, a)).replace(str(HERE.parent), str(ROOT))))
shutil.copy(WEB / "shots.json", OUT); (OUT / "shots").mkdir(exist_ok=True)
if "--linemates-only" not in sys.argv: P.main(); I.main(); X.main()
L.main()
