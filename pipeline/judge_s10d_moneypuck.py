"""§10 gate (d): per-player season xG totals (GOAT xG v1, frozen spec) vs
MoneyPuck I_F_xGoals, 2025-26 regular season. Rank correlation ≥ 0.90.

    python pipeline/judge_s10d_moneypuck.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import SplineTransformer

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"
MP = ROOT / "hockey_mart" / "data" / "external" / "moneypuck"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"


def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.lower().replace(".", "").replace("-", " ").split())


def load_season(fname, season):
    d = pq.read_table(EXT / fname).to_pandas()
    cols = [c for c in ("event", "secondary_type", "period", "period_type", "game_seconds",
                        "game_id", "home_abbr", "away_abbr", "event_team_abbr", "home_skaters",
                        "away_skaters", "home_score", "away_score", "home_goalie_in",
                        "away_goalie_in", "x", "y", "event_player_1_id", "event_player_1_name")
            if c in d.columns]
    d = d[cols]
    d = d[(d["event"].isin(("Shot", "Goal"))) & (d["period_type"] != "SO")
          & (d["home_skaters"].fillna(5) == d["away_skaters"].fillna(5))]
    d["season"] = season
    return d


def feats(ev):
    vc = ev.assign(sgn=np.sign(ev["x"])).groupby(["game_id", "period", "event_team_abbr"])["sgn"] \
           .agg(lambda s: 1.0 if (s > 0).mean() > 0.5 else -1.0).to_dict()
    ev["sign"] = [vc.get((g, p, t), 1.0) for g, p, t in
                  zip(ev["game_id"], ev["period"], ev["event_team_abbr"])]
    ev["nx"], ev["ny"] = ev["x"] * ev["sign"], ev["y"] * ev["sign"]
    ev = ev[np.hypot(89 - ev["nx"], ev["ny"]) <= 105]
    ev["dist"] = np.hypot(89 - ev["nx"], ev["ny"])
    ev["angle"] = np.degrees(np.arctan2(ev["ny"].abs(), 89 - ev["nx"]))
    ev = ev.sort_values(["game_id", "game_seconds"])
    ev["prev_gap_s"] = ev.groupby(["game_id", "event_team_abbr"])["game_seconds"].diff()
    prev_ev = ev.groupby(["game_id", "event_team_abbr"])["event"].shift(1).fillna("none")
    ev["rebound"] = ((ev["prev_gap_s"] <= 3) & prev_ev.isin(("Shot", "Goal"))).astype(float)
    ev["time_since_prev"] = ev["prev_gap_s"].fillna(60.0).clip(upper=60)
    ev["empty_net"] = np.where(ev["event_team_abbr"] == ev["home_abbr"],
                               1 - ev["home_goalie_in"].fillna(1), 1 - ev["away_goalie_in"].fillna(1))
    uneven = (ev["home_skaters"] != ev["away_skaters"]).to_numpy()
    ev["is_pp"] = (uneven & np.where(ev["event_team_abbr"] == ev["home_abbr"],
                                     ev["home_skaters"].to_numpy() > ev["away_skaters"].to_numpy(),
                                     ev["away_skaters"].to_numpy() > ev["home_skaters"].to_numpy())).astype(float)
    ev["shot_type"] = ev["secondary_type"].fillna("unk")
    ev["target"] = (ev["event"] == "Goal").astype(float)
    return ev


def main():
    train = pd.concat([feats(load_season(f"play_by_play_{y + 1}.parquet", y)) for y in range(2010, 2024)])
    val = feats(load_season("play_by_play_2025.parquet", 2024))
    test = feats(load_season("play_by_play_2026.parquet", 2025))

    spl = SplineTransformer(n_knots=5, degree=3).fit(train[["dist", "angle"]].to_numpy())

    def mat(fr):
        return np.hstack([spl.transform(fr[["dist", "angle"]].to_numpy()),
                          fr[["time_since_prev", "empty_net", "rebound", "is_pp"]].to_numpy(),
                          pd.get_dummies(fr[["shot_type"]], columns=["shot_type"]).to_numpy()])

    m1 = LogisticRegression(max_iter=2000).fit(mat(train), train["target"].to_numpy())
    iso = IsotonicRegression(out_of_bounds="clip").fit(
        m1.predict_proba(mat(val))[:, 1], val["target"].to_numpy())
    test["our_xg"] = iso.predict(m1.predict_proba(mat(test))[:, 1])

    ours = test.groupby("event_player_1_name")["our_xg"].sum()
    mp = pd.read_csv(MP / "2026_regular_skaters.csv")
    mp5v5 = mp[mp["situation"] == "5on5"]
    mp_names = {norm(n): x for n, x in zip(mp5v5["name"], mp5v5["I_F_xGoals"]) if pd.notna(x)}
    rows = [(norm(n), x, mp_names.get(norm(n))) for n, x in ours.items() if x > 1.0]
    rows = [(n, x, m) for n, x, m in rows if m is not None]
    a = [r[1] for r in rows]; b = [r[2] for r in rows]
    from scipy.stats import spearmanr, pearsonr
    sp = spearmanr(a, b).statistic
    pe = pearsonr(a, b).statistic
    print(f"gate (d): n={len(rows)} players (xG>1) | Spearman ρ = {sp:.3f} | Pearson r = {pe:.3f} | gate ≥0.90: {'PASS' if sp >= 0.90 else 'FAIL'}")
    top = sorted(rows, key=lambda r: -r[1])[:5]
    print("our top-5:", [(r[0], round(r[1], 1)) for r in top])
    verdict = {"n": len(rows), "spearman": round(float(sp), 3), "pearson": round(float(pe), 3),
               "pass": bool(sp >= 0.90)}
    rep = json.loads((ROOT / "hockey_mart" / "models" / "xg_v1" / "report.json").read_text())
    rep["gate_d_moneypuck"] = verdict
    (ROOT / "hockey_mart" / "models" / "xg_v1" / "report.json").write_text(json.dumps(rep, indent=1))
    print("report.json updated")


if __name__ == "__main__":
    main()
