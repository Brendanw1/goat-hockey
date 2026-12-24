"""Point each RAPM row at its player page, by league id. Ratings are untouched."""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(R/"pipeline"))
from build_id_map import load_map
f = R/"hockey_mart/data/export/web/rapm.json"; d = json.loads(f.read_text()); m = load_map(); a = {p["nhl_pid"]: p["pid"] for p in d["players"]}
for p in d["players"]: p["pid"] = m.get(p["nhl_pid"])
f.write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False)); b = {p["nhl_pid"]: p["pid"] for p in d["players"]}
print("links", sum(v is not None for v in a.values()), "->", sum(v is not None for v in b.values()), "| lost or moved", [(p["name"], a[p["nhl_pid"]], p["pid"]) for p in d["players"] if a[p["nhl_pid"]] and a[p["nhl_pid"]] != p["pid"]])
