"""§15 Player archetypes — clustering on the baked 2025-26 stat table
(xg.json `players` + players.json usage/impact), registered §15.

Methods compared (selection by declared metrics, not vibes):
  KMeans        k in 4..10 by silhouette
  GaussianMixture  k in 2..8 by BIC (soft probabilities kept)
  HDBSCAN       density (sklearn 1.9 native), min_cluster_size=25
  Ward          hierarchical reference at the KMeans-selected k
Validation: silhouette, Davies-Bouldin, bootstrap stability (ARI over 20
resamples, target >= 0.7), and the INTERPRETABILITY gate: per-cluster
top-3 z-feature deviations must read as hockey roles.
Clustering is DESCRIPTIVE — labels/embedding for pages + cluster-mean
pooling prior for a future RAPM basin; never contribution attribution.

    python pipeline/build_archetypes.py
    -> hockey_mart/data/export/web/clusters.json
"""

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, HDBSCAN, AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.metrics import (silhouette_score, davies_bouldin_score,
                             adjusted_rand_score)
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"

FEATURES = ["ixg60", "gf_minus_ixg", "xg_per_att", "avg_dist_ft", "reb_share",
            "reb60", "rush60", "early_share", "early60", "cf_pct", "toi_pg",
            "shift_pg", "attempts"]
LABELS = {  # hockey-readable names for the frontend
    "ixg60": "ixG/60", "gf_minus_ixg": "G−ixG", "xg_per_att": "xG/att",
    "avg_dist_ft": "shot dist", "reb_share": "reb ixG%", "reb60": "reb/60",
    "rush60": "rush/60", "early_share": "early-shift %", "early60": "early/60",
    "cf_pct": "CF%", "toi_pg": "TOI/gp", "shift_pg": "shifts/gp",
    "attempts": "attempts",
}
HIGHER = {f: True for f in FEATURES}
HIGHER["avg_dist_ft"] = False


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--no-rush", action="store_true",
                    help="drop rush/60 from the feature list (ledger §36, variant B)")
    ap.add_argument("--out", default="",
                    help="write here instead of the live clusters.json (to look before publishing)")
    args = ap.parse_args()
    # §36: variant B leaves out rush/60, which rests on the flag §27 found unreliable.
    features = [f for f in FEATURES if f != "rush60"] if args.no_rush else list(FEATURES)
    rerun = args.no_rush or bool(args.out)

    xg = json.loads((WEB / "xg.json").read_text())
    players_doc = json.loads((WEB / "players.json").read_text())
    rows = players_doc["players"] if isinstance(players_doc["players"], list) \
        else list(players_doc["players"].values())
    pmeta = {r["pid"]: r for r in rows}

    stats = pd.DataFrame(xg["players"])
    stats = stats[stats["toi_min"] >= 300].copy()
    stats["cf_pct"] = stats["pid"].map(
        lambda p: (pmeta.get(p, {}).get("impact") or {}).get("cf_pct"))
    stats["toi_pg"] = stats["pid"].map(
        lambda p: (pmeta.get(p, {}).get("usage") or {}).get("toi_pg"))
    stats["shift_pg"] = stats["pid"].map(
        lambda p: (pmeta.get(p, {}).get("usage") or {}).get("shift_pg"))
    stats = stats.dropna(subset=[c for c in features if c not in ("cf_pct",)])
    stats["cf_pct"] = stats["cf_pct"].fillna(stats["cf_pct"].median())
    print(f"players clustered: {len(stats)} (>=300 min), {len(features)} features "
          f"({'without' if args.no_rush else 'with'} rush/60)", flush=True)

    fw = stats[stats["pos"] != "D"].reset_index(drop=True)      # forwards model
    dd = stats[stats["pos"] == "D"].reset_index(drop=True)      # defensemen model
    out = {}
    for tag, frame in (("forwards", fw), ("defensemen", dd)):
        Xs = StandardScaler().fit_transform(frame[features].to_numpy())

        # KMeans: k by silhouette
        best_k, best_s = None, -2
        for k in range(4, 11):
            km = KMeans(n_clusters=k, n_init=10, random_state=9).fit(Xs)
            s = silhouette_score(Xs, km.labels_, sample_size=min(len(Xs), 4000),
                                 random_state=9)
            if s > best_s:
                best_s, best_k = s, k
        km = KMeans(n_clusters=best_k, n_init=10, random_state=9).fit(Xs)

        # GMM: k by BIC
        best_kg, best_bic = None, np.inf
        for k in range(2, 9):
            gmm = GaussianMixture(n_components=k, random_state=9, n_init=2).fit(Xs)
            bic = gmm.bic(Xs)
            if bic < best_bic:
                best_bic, best_kg = bic, k
        gmm = GaussianMixture(n_components=best_kg, random_state=9, n_init=2).fit(Xs)

        # HDBSCAN (density; noise = -1). Tuning pass (declared): the
        # first run at min_cluster_size=25 flagged 100% noise — 13-D
        # standardized stat vectors have no dense cores at that size.
        # Retry ladder: 15 -> 10 with min_samples=5.
        hdb = None
        for mcs in (25, 15, 10):
            hdb = HDBSCAN(min_cluster_size=mcs, min_samples=5).fit(Xs)
            n_cl = len(set(hdb.labels_)) - (1 if -1 in hdb.labels_ else 0)
            if n_cl > 0 and (hdb.labels_ == -1).mean() < 0.5:
                break

        # Ward reference at the KMeans k
        ward = AgglomerativeClustering(n_clusters=best_k, linkage="ward").fit(Xs)

        # bootstrap stability: ARI over 20 row-resamples (KMeans + HDBSCAN)
        def ari_stability(fit_fn, labels_ref):
            aris = []
            rng = np.random.default_rng(9)
            n = len(Xs)
            for _ in range(20):
                idx = rng.choice(n, n, replace=True)
                try:
                    lab = fit_fn(Xs[idx])
                    aris.append(adjusted_rand_score(labels_ref[idx], lab))
                except Exception:
                    continue
            return float(np.nanmean(aris)) if aris else float("nan")

        ari_km = ari_stability(lambda x: KMeans(n_clusters=best_k, n_init=5,
                                                random_state=1).fit_predict(x), km.labels_)
        ari_hdb = ari_stability(lambda x: HDBSCAN(min_cluster_size=25).fit_predict(x),
                                hdb.labels_)

        sil_km = silhouette_score(Xs, km.labels_, sample_size=min(len(Xs), 4000),
                                  random_state=9)
        sil_hdb = silhouette_score(Xs, hdb.labels_, sample_size=min(len(Xs), 4000),
                                   random_state=9) if len(set(hdb.labels_)) > 1 else float("nan")
        db_km = davies_bouldin_score(Xs, km.labels_)

        # interpretability: per-cluster top-3 z-deviations (must read as roles)
        zdf = pd.DataFrame(Xs, columns=features)
        profiles = {}
        for c in sorted(set(km.labels_)):
            m = km.labels_ == c
            means = zdf[m].mean()
            tops = means.reindex(sorted(means.index, key=lambda f: -abs(means[f])))[:3]
            profiles[int(c)] = {"n": int(m.sum()), "top": [
                {"feature": LABELS[f], "z": round(float(v), 2),
                 "dir": "high" if v > 0 else "low"} for f, v in tops.items()]}
        print(f"[{tag}] kmeans k={best_k} sil {best_s:.3f} db {db_km:.2f} "
              f"ARI {ari_km:.2f} | gmm k={best_kg} | hdbscan clusters "
              f"{len(set(hdb.labels_)) - (1 if -1 in hdb.labels_ else 0)} "
              f"noise {(hdb.labels_ == -1).mean():.0%} ARI {ari_hdb:.2f}", flush=True)
        for c, pr in profiles.items():
            print(f"   cluster {c} (n={pr['n']}): "
                  + ", ".join(f"{t['feature']} {t['dir']} ({t['z']:+.1f})" for t in pr["top"]),
                  flush=True)

        # 2-D embedding for the frontend (PCA on standardized features)
        pca = PCA(n_components=2, random_state=9).fit(Xs)
        xy = pca.transform(Xs)

        out[tag] = {
            "kmeans_k": best_k, "silhouette": round(float(best_s), 3),
            "davies_bouldin": round(float(db_km), 3), "ari_kmeans": round(ari_km, 3),
            "gmm_k": best_kg, "hdbscan_clusters": int(len(set(hdb.labels_))
                                                       - (1 if -1 in hdb.labels_ else 0)),
            "hdbscan_noise_share": round(float((hdb.labels_ == -1).mean()), 3),
            "ari_hdbscan": round(ari_hdb, 3),
            "profiles": profiles,
            "players": [
                {"pid": int(r.pid), "name": r.name, "team": r.team, "pos": r.pos,
                 "cluster": int(km.labels_[i]),
                 "soft": [round(float(p), 3) for p in
                          gmm.predict_proba(Xs[i:i + 1])[0]][:best_kg],
                 "hdbscan": int(hdb.labels_[i]),
                 "x": round(float(xy[i, 0]), 2), "y": round(float(xy[i, 1]), 2)}
                for i, r in enumerate(frame.itertuples(index=False))],
        }

    doc = {"season": "2025-26", "features": [LABELS[f] for f in features],
           "registered": "RESULTS-HOCKEY §36 (rerun of §15)" if rerun else "RESULTS-HOCKEY §15",
           "variant": ("B, without rush/60" if args.no_rush else "A, with rush/60") if rerun else "§15",
           **out}
    target = Path(args.out) if args.out else WEB / "clusters.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, separators=(",", ":")))
    print(f"{target.name} written", flush=True)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
