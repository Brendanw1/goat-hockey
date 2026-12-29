"""judge.py — the §36 gates for the cluster rerun: G3 (agreement with the live
labels) and the reported change of group. G1 and G2 are read from the run logs.

    python judge.py            from anywhere; paths are relative to the repo
"""

import json
from pathlib import Path

from sklearn.metrics import adjusted_rand_score

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
OUT = Path(__file__).resolve().parent / "out"

live = json.loads((WEB / "clusters.json").read_text())
for variant in ("A", "B"):
    new = json.loads((OUT / f"{variant}.json").read_text())
    print(f"=== variant {new['variant']}: {len(new['forwards']['players']) + len(new['defensemen']['players'])} players")
    for tag in ("forwards", "defensemen"):
        old_lab = {p["pid"]: p["cluster"] for p in live[tag]["players"]}
        new_lab = {p["pid"]: p["cluster"] for p in new[tag]["players"]}
        shared = sorted(set(old_lab) & set(new_lab))
        ari = adjusted_rand_score([old_lab[p] for p in shared], [new_lab[p] for p in shared])
        # Best match: for each new cluster, the live cluster most of its players had.
        pairs = {}
        for p in shared:
            pairs.setdefault(new_lab[p], {}).setdefault(old_lab[p], 0)
            pairs[new_lab[p]][old_lab[p]] += 1
        best = {n: max(c.items(), key=lambda kv: kv[1])[0] for n, c in pairs.items()}
        same = sum(1 for p in shared if best[new_lab[p]] == old_lab[p])
        g1 = {"A": {"forwards": 0.53, "defensemen": 0.51}, "B": {"forwards": 0.56, "defensemen": 0.60}}[variant][tag]
        live_g1 = live[tag]["ari_kmeans"]
        print(f"  {tag}: live n={len(old_lab)} k={live[tag]['kmeans_k']}, new n={len(new_lab)} k={new[tag]['kmeans_k']}, "
              f"shared {len(shared)}")
        print(f"    G1 stability: new {g1:.2f} against live {live_g1:.3f} -> {'PASS' if g1 >= live_g1 else 'FAIL'} "
              f"(section 15 target 0.7)")
        print(f"    G3 agreement: ARI {ari:.2f} between new and live labels -> {'PASS' if ari >= 0.6 else 'FAIL'}; "
              f"after matching each new cluster to the live cluster most of its players had, "
              f"{same} of {len(shared)} players ({same / len(shared):.0%}) keep their group")
