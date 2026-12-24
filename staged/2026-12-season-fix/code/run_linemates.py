import sys, shutil
from pathlib import Path
H=Path(__file__).resolve().parent; REPO=H.parents[2]
sys.path.insert(0,str(REPO/'pipeline')); sys.path.insert(0,str(H))
import build_linemates as B
O=H.parent/'out'; W=REPO/'hockey_mart/data/export/web'
B.MART=REPO/'hockey_mart/data/mart'; B.OUT=O
shutil.copy(W/'players.json',O/'players.json'); B.main(); (O/'players.json').unlink()
