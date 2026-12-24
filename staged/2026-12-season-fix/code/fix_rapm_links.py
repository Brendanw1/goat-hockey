"""Drop RAPM page links that point at a different person.

build_id_map.py falls back to last name + first initial, so Michael Stone links
to Mark Stone's page. Run after run_career.py. Reads out/rapm.json, rewrites its
`pid` fields only; the ratings are untouched.
"""
import json, re, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "out" / "rapm.json"
SAME = {8481582, 8479372, 8480813}      # Nick Robertson, Josh Mahura, Joe Veleno: one man, two spellings
OTHER = {8480222}                       # Sebastian Aho the defenseman; page 368 is Carolina's center
norm = lambda s: re.sub("[^a-z]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())
page = {p["pid"]: p["name"] for p in json.loads((ROOT / "hockey_mart/data/export/web/players.json").read_text())["players"] if p["pid"]}
doc = json.loads(OUT.read_text()); cut = []
for p in doc["players"]:
    if p["pid"] and (p["nhl_pid"] in OTHER or (p["nhl_pid"] not in SAME and norm(p["name"]) != norm(page.get(p["pid"])))):
        cut.append((p["name"], page.get(p["pid"]))); p["pid"] = None
ids = [p["pid"] for p in doc["players"] if p["pid"]]
assert len(ids) == len(set(ids)), "a page still has two players"
OUT.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False))
print(len(cut), "links removed:", cut); print(len(ids), "links kept")
