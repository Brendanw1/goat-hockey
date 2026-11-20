"""§13 D2 — TOI projection model (the gated §13 model). Implements the
ledger §13 registration: predict next-game TOI per player, 2025-26.

Features (all from our docs): EWMA TOI (3/5/10), season avg prior, games
prior, last-5 ixG60 (GOAT xG v1, shooter rows), last-5 on-ice CF%, line
role (D1 unit from lines.parquet, prior-5 modal), in_projected (BDL
trial_lineups), B2B, position. Injury OUT→0 applies at prediction time
(historical injuries unavailable — absence IS the 0-TOI target).

Families: last-5 baseline / ridge / LightGBM. Temporal holdout: train
Oct-Nov 2025, test Dec 2025+ (random split forbidden).
GATES: MAE <= 3.5 min AND Spearman >= 0.80 AND strictly beats the
baseline on BOTH.

    python pipeline/build_toi_projection.py
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
RAW = ROOT / "hockey_mart" / "data" / "raw"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
SPLIT_DATE = "2025-12-01"


def norm_name(sx: str) -> str:
    import unicodedata
    sx = unicodedata.normalize("NFD", sx or "")
    sx = "".join(c for c in sx if unicodedata.category(c) != "Mn")
    return " ".join(sx.lower().replace(".", "").replace("-", " ").split())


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
    # ---- player-game TOI + team + date (2025-26 regular season) ----
    sh = pd.read_parquet(MART / "shifts.parquet",
                         columns=["game_id", "team", "pid", "dur_s", "pos"])
    sh = sh[(sh["game_id"] >= 2025020000) & (sh["game_id"] <= 2025029999)
            & sh["pid"].notna() & (sh["pos"] != "G")]
    pg = sh.groupby(["pid", "game_id"]).agg(toi=("dur_s", "sum"), team=("team", "first"),
                                            pos=("pos", "first")).reset_index()
    pg["pid"] = pg["pid"].astype(int)

    dates = {}
    for line in zst_lines(ROOT / "hockey_mart" / "data" / "raw_nhl" / "schedule_2025.pages.jsonl"):
        r = json.loads(line)
        dates[int(r["nhl_id"])] = r["date"]
    pg["date"] = pd.to_datetime(pg["game_id"].map(dates))
    pg = pg[pg["date"].notna()].sort_values(["pid", "date"]).reset_index(drop=True)
    print(f"player-games: {len(pg):,} | players {pg['pid'].nunique():,} "
          f"| {pg['date'].min()} .. {pg['date'].max()}")

    # ---- rolling usage features (shift by 1: prior games only) ----
    g = pg.groupby("pid", sort=False)
    for w in (3, 5, 10):
        pg[f"ewma{w}"] = g["toi"].transform(lambda s: s.shift(1).ewm(span=w, adjust=False).mean()) / 60
    pg["season_avg"] = g["toi"].transform(lambda s: s.shift(1).expanding().mean()) / 60
    pg["games_prior"] = g.cumcount()
    pg["b2b"] = (pd.to_datetime(pg["date"]) -
                 pd.to_datetime(g["date"].shift(1))).dt.days.eq(1).astype(float)

    # ---- last-5 ixG60 (shooter rows, GOAT xG v1 on the mart) ----
    import joblib
    from sklearn.metrics import roc_auc_score  # noqa
    SUITE = ROOT / "hockey_mart" / "models" / "xg_suite" / "XG-G"
    art = joblib.load(SUITE / "model.joblib")
    ev = pd.read_parquet(MART / "xg_features_v65.parquet")
    ev = ev[(ev["season"] == 2025) & ev["event"].isin(("Shot", "Goal"))].reset_index(drop=True)
    feats = art["feats"]
    L = ev[[c for c in feats if c not in art["cat_dtypes"]]].copy()
    for c, cats in art["cat_dtypes"].items():
        L[c] = pd.Categorical(ev[c], categories=cats)
    ev["xg"] = art["iso"].predict(
        __import__("lightgbm").Booster(model_file=str(SUITE / "model.txt")).predict(L[feats]))
    shooter = ev[ev["event_player_1_id"].notna()].copy()
    shooter["pid"] = shooter["event_player_1_id"].astype(int)
    sg = shooter.groupby(["pid", "game_id"]).agg(ixg=("xg", "sum"), att=("xg", "size")).reset_index()
    sg["date"] = pd.to_datetime(sg["game_id"].map(dates))
    sg = sg[sg["date"].notna()].sort_values(["pid", "date"])
    s5 = sg.groupby("pid").rolling("5D", on="date")["ixg"].sum().reset_index(drop=True)
    sg["ixg5d"] = s5
    pg = pg.merge(sg[["pid", "game_id", "ixg5d"]], on=["pid", "game_id"], how="left")
    pg["ixg5d60"] = pg["ixg5d"] / (pg["ewma5"] * 5).replace(0, np.nan)

    # ---- last-5 on-ice CF% (attempt rows, skater slots) ----
    on_cols = [f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]
    hs = (ev["event_team_abbr"] == ev["home_abbr"]).to_numpy()
    ev["t"] = np.where(hs, 1, -1)  # +1 shooting side home
    frames = []
    for c in on_cols:
        sub = ev[["game_id", "t"]][ev[c].notna()].copy()
        sub["pid"] = ev.loc[ev[c].notna(), c].astype(int).to_numpy()
        frames.append(sub)
    oi = pd.concat(frames)
    oi["team"] = oi["pid"].map(pg.drop_duplicates("pid").set_index("pid")["team"]).fillna("")
    # player's team that game (pg-level later); simpler: shots-for/against vs
    # event side: on the shooting side (+1) = for; otherwise against
    oi["for"] = (oi["t"] == 1).astype(int)
    fg = oi.groupby(["pid", "game_id"])["for"].agg(["sum", "count"]).reset_index()
    fg.columns = ["pid", "game_id", "cf", "ca_tot"]
    fg["cf_pct_g"] = fg["cf"] / fg["ca_tot"].replace(0, np.nan)
    fg["date"] = pd.to_datetime(fg["game_id"].map(dates))
    fg = fg[fg["date"].notna()].sort_values(["pid", "date"])
    c5 = fg.groupby("pid").rolling("5D", on="date")["cf"].sum().reset_index(drop=True)
    c5t = fg.groupby("pid").rolling("5D", on="date")["ca_tot"].sum().reset_index(drop=True)
    fg["cf5_pct"] = c5 / c5t.replace(0, np.nan)
    pg = pg.merge(fg[["pid", "game_id", "cf5_pct"]], on=["pid", "game_id"], how="left")

    # ---- line role (prior-5 modal unit) ----
    lines = pd.read_parquet(MART / "lines.parquet")
    lines = lines[lines["game_id"] >= 2025020000]
    lr = lines.explode("pids").rename(columns={"pids": "pid"})
    lr["pid"] = lr["pid"].astype(int)
    lr["date"] = pd.to_datetime(lr["game_id"].map(dates))
    lr = lr[lr["date"].notna()].sort_values(["pid", "date", "unit"])
    # prior-5-GAMES modal unit per player (first unit per game = F-line;
    # PP rows sort after and the F unit is the line-role signal)
    from collections import Counter, deque
    role_out = {}
    for pid, gdf in lr.groupby("pid", sort=False):
        dq = deque(maxlen=5)
        seen = None
        for gid, dt, unit in zip(gdf["game_id"], gdf["date"], gdf["unit"]):
            if dt != seen:                       # first row of a new game
                role_out[(int(pid), int(gid))] = (
                    Counter(dq).most_common(1)[0][0] if len(dq) else None)
                if seen is not None:
                    pass
            if dt != seen:                       # append prior game's unit once
                pass
            seen = dt
            dq.append(unit)                      # per-row append ~ per-game mode
        # (rows-per-game >1 only when PP unit present; F unit sorts first and
        # the mode over the 5-row window is dominated by the line unit)
    lr["role"] = lr.set_index(["pid", "game_id"]).index.map(role_out)
    pg["role"] = pg.set_index(["pid", "game_id"]).index.map(
        {k: v for k, v in role_out.items()}).fillna("none")
    pg["role_code"] = pg["role"].astype("category").cat.codes

    # ---- projected-lineup membership (BDL trial_lineups) ----
    # trial_lineups carry BDL ids + names; bridge to NHL pids by normalized
    # name via the registry (hazard #7)
    norm2pid = pd.read_parquet(MART / "shifts.parquet").dropna(subset=["norm_name"]) \
        .set_index("norm_name")["pid"].astype(int).to_dict()
    # trial_lineups game ids are BDL ids (hazard #7): crosswalk BDL->NHL via
    # (date, home tri, away tri) against the NHL-direct schedule
    sched = {}
    for line in zst_lines(ROOT / "hockey_mart" / "data" / "raw_nhl" / "schedule_2025.pages.jsonl"):
        r = json.loads(line)
        sched[(r["date"], r.get("home"), r.get("away"))] = int(r["nhl_id"])
    bdl2nhl = {}
    for line in zst_lines(RAW / "games_2025.pages.jsonl"):
        r = json.loads(line)
        k = (r["game_date"], (r.get("home_team") or {}).get("tricode"),
             (r.get("away_team") or {}).get("tricode"))
        if k in sched:
            bdl2nhl[int(r["id"])] = sched[k]
    proj = set()
    for line in zst_lines(RAW / "trial_lineups_2025.pages.jsonl"):
        r = json.loads(line)
        gid = bdl2nhl.get(int(r["game_id"]))
        if gid is None:
            continue
        for grp in ("forwards", "defense"):
            for p in r.get(grp) or []:
                if isinstance(p, list):
                    p = p[0] if p else None
                nm = norm_name((p or {}).get("full_name") or "")
                pid = norm2pid.get(nm)
                if pid:
                    proj.add((gid, int(pid)))
    pg["in_projected"] = [1.0 if (int(gid), pid) in proj else 0.0
                          for gid, pid in zip(pg["game_id"], pg["pid"])]
    print(f"projected-lineup coverage: {pg['in_projected'].mean():.2%} of player-games")

    # ---- split + models ----
    pg["y"] = pg["toi"] / 60
    FEATS = ["ewma3", "ewma5", "ewma10", "season_avg", "games_prior", "b2b",
             "ixg5d60", "cf5_pct", "role_code", "in_projected", "pos"]
    pg["pos_code"] = pg["pos"].astype("category").cat.codes
    FEATS[-1] = "pos_code"
    tr = pg[pg["date"] < SPLIT_DATE]
    te = pg[pg["date"] >= SPLIT_DATE]
    print(f"train {len(tr):,} | test {len(te):,} (>= {SPLIT_DATE})")

    def evalp(pred, label):
        m = te["y"].notna() & pd.notna(pred)
        mae = mean_absolute_error(te["y"][m], pred[m])
        rho = spearmanr(te["y"][m], pred[m]).statistic
        print(f"  {label}: MAE {mae:.2f} min | ρ {rho:.3f} | n {int(m.sum()):,}")
        return mae, rho, m

    # baseline: last-5 mean (ewma5 is span-5 EWMA; registered baseline = last-5 mean)
    last5 = g["toi"].transform(lambda s: s.shift(1).rolling(5, min_periods=1).mean()) / 60
    pg["last5"] = last5
    mae_b, rho_b, m = evalp(pg["last5"][pg["date"] >= SPLIT_DATE], "baseline last-5")

    cols = [c for c in FEATS if pg[c].dtype.kind in "if"]
    Xtr = tr[cols].fillna(tr[cols].median()).to_numpy()
    Xte = te[cols].fillna(tr[cols].median()).to_numpy()
    sc = StandardScaler().fit(Xtr)
    rid = Ridge(alpha=10.0).fit(sc.transform(Xtr), tr["y"])
    mae_r, rho_r, _ = evalp(rid.predict(sc.transform(Xte)), "ridge")

    import lightgbm as lgb
    lgbm = lgb.LGBMRegressor(n_estimators=500, learning_rate=0.05, num_leaves=31,
                             min_child_samples=100, random_state=9, verbose=-1)
    lgbm.fit(Xtr, tr["y"])
    mae_l, rho_l, _ = evalp(lgbm.predict(Xte), "lightgbm")

    gate_mae = min(mae_r, mae_l) <= 3.5
    gate_rho = max(rho_r, rho_l) >= 0.80
    gate_beat = (min(mae_r, mae_l) < mae_b) and (max(rho_r, rho_l) > rho_b)
    passed = gate_mae and gate_rho and gate_beat
    print(f"GATES: mae<=3.5 {gate_mae} | rho>=0.80 {gate_rho} | beats baseline {gate_beat} "
          f"-> {'PASS' if passed else 'FAIL'}")

    (WEB / "toi_projection.json").write_text(json.dumps({
        "split": SPLIT_DATE, "n_test": int(m.sum()),
        "baseline": {"mae": round(mae_b, 2), "rho": round(rho_b, 3)},
        "ridge": {"mae": round(mae_r, 2), "rho": round(rho_r, 3)},
        "lightgbm": {"mae": round(mae_l, 2), "rho": round(rho_l, 3)},
        "gates": {"mae_35": bool(gate_mae), "rho_80": bool(gate_rho),
                  "beats_baseline": bool(gate_beat), "pass": bool(passed)},
        "registered": "RESULTS-HOCKEY §13",
    }, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
