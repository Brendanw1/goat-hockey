"""Surface GOAT xG v2 (§12, re-tested in §31) into the web docs: tooltips, player tiles, leaderboards,
rankings by position. Deterministic bake, no training: the frozen model scores the
shot table.

    python pipeline/build_xg_surface.py
    -> shots/game_*.json  xg filled (equal-strength attempts only; others stay null)
    -> shots_player/<league id>.json  one player's attempts for the map on his page, read
                          from the game files once they are filled
    -> players.json       impact.ixg / ixg60 / gf_minus_ixg / ixg_attempts
    -> xg.json            2025-26 boards
    -> rankings.json      2025-26 and 2026-27, by position, skaters by chances created
                          (ledger §32) with the rank on own shots beside it

The repaired model of §31 failed its gate, so the model is unchanged. What §31 did
change: rates divide equal-strength xG by equal-strength minutes, not by all minutes, playoffs
included. A shot at a truly empty net is not scored. Only regular-season games count.

Inputs in data/mart/: xg_shots_v66.parquet (shots from 2025-26 on) and
player_minutes.parquet (seconds per player, game and state). Both come from
staged/2026-12-xg-refit/ and stop at the last game pulled there, so the rankings carry
their own date and do not advance with the nightly refresh.

Each document carries its data date (pipeline/docstamp.py). The xG boards are a finished
season. The rankings' current season stops where the model tables stop, and its document
says so in a caveat, which the check would otherwise refuse as stale.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from docstamp import stamp  # noqa: E402
from build_shots_full import write_player_files  # noqa: E402 — a player's map, from the filled game files
MART = ROOT / "hockey_mart" / "data" / "mart"
WEB = ROOT / "hockey_mart" / "data" / "export" / "web"
SUITE = ROOT / "hockey_mart" / "models" / "xg_suite"
SEASON = 2025
AUC_2026 = 0.7485   # §31: this frozen model on 25,679 shots of 2026-27, a season it never saw
FLOORS = {2025: (500, 500), 2026: (250, 200)}   # equal-strength minutes; goalie shots faced
# The §32 passing table, one row per skater and season, copied from
# staged/2026-12-passing/data on 2026-12-29 (ledger, §32 application). The study's
# own code, in that folder, built it. The second table is each rank's 80% range
# from its 400 resamplings of a season's games.
PASSING_TABLE = MART / "rates_ev.parquet"
PASSING_RANGE = MART / "rank_range_passing.parquet"
# What the ranking adds and the one test it did not pass, kept in the document so
# the page cannot describe it differently from the ledger.
PASSING = {
    "section": "§32",
    "method": "own expected goals plus expected first assists, per 60 even-strength minutes",
    "published": "2026-12-29",
    "basis": "the owner's ruling",
    "gates": {"P1": "FAIL", "P2": "PASS", "P3": "PASS", "P4": "PASS", "P5": "PASS"},
    "p1": "assists from the play-by-play equal the box scores for 99.1% of 1,773 player-seasons, against 99.5% required",
}


def score(rows: pd.DataFrame, model: str) -> np.ndarray:
    """Goal probability for each row from a frozen suite model."""
    art = joblib.load(SUITE / model / "model.joblib")
    x = rows[art["feats"]].copy()
    for c, cats in art["cat_dtypes"].items():
        x[c] = pd.Categorical(x[c], categories=cats)
    raw = lgb.Booster(model_file=str(SUITE / model / "model.txt")).predict(x)
    return np.clip(art["iso"].predict(raw), 1e-4, 1 - 1e-4)


def rankings(ev: pd.DataFrame, mins: pd.DataFrame, people: dict, rapm: dict) -> dict:
    """Skaters by chances created per 60 even-strength minute (own xG plus expected
    first assists, ledger §32) and goalies by goals saved, inside each position.
    `was` is a skater's rank on own shots alone, the method until 2026-12-29;
    `lo` and `hi` bound the rank's 80% range when the season's games are resampled.
    The assists come from the passing table, not from here: if it lacks a skater
    who meets the floor, the build stops rather than rank him on nothing."""
    box = pd.read_parquet(MART / "box_player_game.parquet",
                          filters=[("season", "in", list(FLOORS))])
    box = box[box["game_id"] // 10_000 % 100 == 2].sort_values("game_id")
    rates = pd.read_parquet(PASSING_TABLE)
    ranges = pd.read_parquet(PASSING_RANGE)
    seasons = {}
    for y, (min_floor, shot_floor) in FLOORS.items():
        b = box[(box["season"] == y) & (box["toi_s"] > 0)]
        who = b.groupby("nhl_pid").agg(name=("name", "last"), team=("team", "last"),
                                       pos=("pos", lambda p: p.mode().iloc[0]), gp=("game_id", "size"))
        d = ev[(ev["season"] == y) & ev["event_player_1_id"].notna()]
        t = mins[mins["season"] == y].groupby("pid")[["all_s", "eq_s"]].sum() / 60
        s = d.groupby(d["event_player_1_id"].astype(int)).agg(
            g=("target", "sum"), xg=("xg", "sum"))
        s = who[who["pos"] != "G"].join(t, how="inner").join(s).fillna({"g": 0, "xg": 0})
        s = s[s["eq_s"] >= min_floor]
        s["x60"] = s["xg"] / s["eq_s"] * 60
        r = rates.loc[y].reindex(s.index)
        if r["cr32"].isna().any() or (r["pos"] != s["pos"]).any():
            missing = sorted(int(i) for i in s.index[r["cr32"].isna() or (r["pos"] != s["pos"])])
            raise SystemExit(f"the passing table does not cover every skater of {y} at his position: "
                             f"{len(missing)} differ, e.g. {missing[:5]}")
        s["xa60"], s["c60"] = r["xa32"], r["cr32"]
        s = s.join(ranges[ranges["season"] == y].set_index("pid")[["lo", "hi"]])
        s["rk"] = s.groupby("pos")["c60"].rank(ascending=False, method="min").astype(int)
        s["was"] = s.groupby("pos")["x60"].rank(ascending=False, method="min").astype(int)
        k = d[d["event_goalie_id"].notna()]
        k = k.groupby(k["event_goalie_id"].astype(int)).agg(
            sa=("target", "size"), ga=("target", "sum"), xga=("xg", "sum"))
        k = who[who["pos"] == "G"].join(k, how="inner")
        k = k[k["sa"] >= shot_floor]
        k["gsax"] = k["xga"] - k["ga"]
        k["rk"] = k["gsax"].rank(ascending=False, method="min").astype(int)

        def base(i, r):
            p = people.get(int(i)) or {}
            born, day = p.get("birth"), (y + 1, 1, 31)
            age = None
            if born:
                by, bm, bd = map(int, born[:10].split("-"))
                age = day[0] - by - ((day[1], day[2]) < (bm, bd))
            return {"pid": p.get("pid"), "name": p.get("name") or r["name"], "team": r["team"], "age": age,
                    "gp": int(r["gp"]), "rk": int(r["rk"])}
        sk = [{**base(i, r), "was": int(r["was"]), "pos": r["pos"], "min": round(r["eq_s"]), "g": int(r["g"]),
               "xg": round(r["xg"], 2), "x60": round(r["x60"], 4), "xa60": round(r["xa60"], 4),
               "c60": round(r["c60"], 4), "lo": int(r["lo"]), "hi": int(r["hi"]),
               "gx": round(r["g"] - r["xg"], 2),
               "off": (rapm.get(int(i)) or {}).get("off82"), "def": (rapm.get(int(i)) or {}).get("def82")}
              for i, r in s.sort_values("c60", ascending=False).iterrows()]
        gl = [{**base(i, r), "sa": int(r["sa"]), "ga": int(r["ga"]), "xga": round(r["xga"], 2),
               "gsax": round(r["gsax"], 2), "sv": round(1 - r["ga"] / r["sa"], 4)}
              for i, r in k.sort_values("gsax", ascending=False).iterrows()]
        seasons[str(y)] = {"label": f"{y}-{str(y + 1)[2:]}", "through": str(d["game_date"].max())[:10],
                           "status": "live" if y == max(FLOORS) else "final",
                           "games": int(d["game_id"].nunique()), "min_floor": min_floor,
                           "shot_floor": shot_floor, "rank_by": "c60", "skaters": sk, "goalies": gl}
    return seasons


def main() -> int:
    ev = pd.read_parquet(MART / "xg_shots_v66.parquet")
    ev = ev[ev["empty_true"] == 0].reset_index(drop=True)
    onnet = ev["event"].isin(("Shot", "Goal")).to_numpy()
    val_auc = AUC_2026
    ev["xg"] = score(ev, "XG-G")
    # §10 amendment coverage: missed rows keep their scored xg at INFERENCE
    # (deserved xG — "if it flew true"); boards stay on-net, tooltips carry
    # both. Missed = frame-hits (posts/crossbar) + all wide misses.
    ev_miss = ev[~onnet].copy().reset_index(drop=True)
    ev = ev[onnet].copy().reset_index(drop=True)   # boards: on-net only
    print(f"[GOAT xG v2] 2026-27 test AUC {val_auc:.4f} (§31) | "
          f"inference rows: {len(ev_miss):,} missed (deserved xG)", flush=True)

    # ---- 1. shot tooltips (EV match on game/period/name/clock) ----
    key = ["game_id", "period", "period_time"]
    lut = {}
    for src in (ev, ev_miss):
        for g, p, t, n, x in zip(src["game_id"], src["period"], src["period_time"],
                                 src["event_player_1_name"], src["xg"]):
            if pd.notna(n) and pd.notna(t) and pd.notna(x):
                lut.setdefault((int(g), int(p), str(t), str(n)), []).append(float(x))
    n_files = n_filled = 0
    for f in (WEB / "shots").glob("game_*.json"):
        doc = json.loads(f.read_text())
        ch = False
        for s in doc["shots"]:
            # The model scores no blocked shot. Until 2026-12-29 one that shared a
            # clock reading with the shooter's own shot or miss took its value.
            if s["ty"] == "block":
                continue
            k = (int(s["g"]), int(s["p"]), str(s["tm"]), str(s["s"]))
            vals = lut.get(k)
            if vals:
                s["xg"] = round(sum(vals) / len(vals), 3)   # dup-clock avg (rare)
                n_filled += 1
                ch = True
        if ch:
            f.write_text(json.dumps(doc, separators=(",", ":")))
        n_files += 1
    print(f"[tooltips] {n_filled:,} shots xG-filled across {n_files} game docs")
    # A player's own map is filed from the game files as they are now, hover value
    # included, so it shows what the game pages show.
    print(f"[player maps] {write_player_files():,} player files from the filled game files")

    # ---- 2. player impact + leaderboards (current season) ----
    # id-space hazard #7: players.json pid = page id, mart = league id. Page rows
    # carry both, so this joins on the league id.
    ev = ev[ev["regular"]]
    s = ev[(ev["season"] == SEASON) & ev["event_player_1_id"].notna()].copy()
    s["pid"] = s["event_player_1_id"].astype(int)
    agg = s.groupby("pid").agg(xg=("xg", "sum"), goals=("target", "sum"),
                               attempts=("xg", "size"))

    players_doc = json.loads((WEB / "players.json").read_text())
    rows = players_doc["players"] if isinstance(players_doc["players"], list) \
        else list(players_doc["players"].values())
    lookup = {r["nhl_pid"]: r for r in rows if r["nhl_pid"]}.get
    mins = pd.read_parquet(MART / "player_minutes.parquet")
    mine = mins[mins["season"] == SEASON].groupby("pid")
    ev_min = (mine["eq_s"].sum() / 60).to_dict()
    all_min, played = (mine["all_s"].sum() / 60).to_dict(), mine.size().to_dict()
    n_imp = 0
    board = []
    for pid, r in agg.iterrows():
        pr = lookup(int(pid))
        if pr is None:
            continue
        toi = ev_min.get(int(pid), 0)
        imp = pr.get("impact") or {}
        imp["ixg"] = round(float(r.xg), 1)
        imp["ixg60"] = round(float(r.xg) / toi * 60, 2) if toi else None
        imp["gf_minus_ixg"] = round(float(r.goals) - float(r.xg), 1)
        imp["ixg_attempts"] = int(r.attempts)
        pr["impact"] = imp
        n_imp += 1
        board.append({"pid": pr["pid"], "name": pr["name"], "team": pr.get("team"),
                      "pos": pr.get("pos"), "toi_min": round(all_min.get(int(pid), 0)),
                      "ev_min": round(toi),
                      "ixg": round(float(r.xg), 1),
                      "ixg60": round(float(r.xg) / toi * 60, 2) if toi else None,
                      "gf_minus_ixg": round(float(r.goals) - float(r.xg), 1),
                      "attempts": int(r.attempts)})
    (WEB / "players.json").write_text(json.dumps(players_doc, separators=(",", ":")))
    print(f"[players] impact xG fields written for {n_imp} players")

    # ---- full stat table (per-player, 2025-26) for the interactive boards:
    # rebound / rush / early-shift / shot-quality profile columns ----
    s["reb_att"] = s["rebound"]
    s["reb_goal"] = s["rebound"] * s["target"]
    s["reb_xg"] = s["xg"] * s["rebound"]
    s["rush_att"] = s["rush_v2"]
    s["rush_goal"] = s["rush_v2"] * s["target"]
    s["early_att"] = np.where(s["time_into_shift_s"] <= 20, 1.0, 0.0)
    s["early_goal"] = s["early_att"] * s["target"]
    s["early_xg"] = s["xg"] * s["early_att"]
    full = s.groupby("pid").agg(
        attempts=("xg", "size"), goals=("target", "sum"), ixg=("xg", "sum"),
        avg_dist=("dist", "mean"), reb_att=("reb_att", "sum"),
        reb_goal=("reb_goal", "sum"), reb_xg=("reb_xg", "sum"),
        rush_att=("rush_att", "sum"), rush_goal=("rush_goal", "sum"),
        early_att=("early_att", "sum"), early_goal=("early_goal", "sum"),
        early_xg=("early_xg", "sum"))
    stats = []
    for pid, r in full.iterrows():
        pr = lookup(int(pid))
        if pr is None:
            continue
        toi, games = ev_min.get(int(pid), 0), played.get(int(pid), 0)
        stats.append({
            "pid": pr["pid"], "name": pr["name"], "team": pr.get("team"),
            "pos": pr.get("pos"), "toi_min": round(all_min.get(int(pid), 0)),
            "ev_min": round(toi), "games": games,
            "attempts": int(r.attempts), "goals": int(r.goals),
            "ixg": round(float(r.ixg), 1),
            "ixg60": round(float(r.ixg) / toi * 60, 2) if toi else None,
            "gf_minus_ixg": round(float(r.goals) - float(r.ixg), 1),
            "xg_per_att": round(float(r.ixg) / max(int(r.attempts), 1), 3),
            "avg_dist_ft": round(float(r.avg_dist), 1),
            "reb_share": round(float(r.reb_xg) / max(float(r.ixg), 1e-9) * 100, 1)
                         if r.ixg > 0 else None,
            "reb60": round(float(r.reb_att) / toi * 60, 2) if toi else None,
            "rush60": round(float(r.rush_att) / toi * 60, 2) if toi else None,
            "early_share": round(float(r.early_att) / max(int(r.attempts), 1) * 100, 1),
            "early60": round(float(r.early_att) / toi * 60, 2) if toi else None,
        })
    q = [b for b in board if b["ev_min"] >= 300]
    doc = {"season": f"{SEASON}-{SEASON + 1}",
           **stamp(ev.loc[ev["season"] == SEASON, "game_date"].max(), "final", SEASON),
           "model": {"name": "GOAT xG v2", "val_auc": round(float(val_auc), 4),
                     "spec": "LightGBM on distance, angle, the event before, rebounds, flurries, "
                             "puck travel and time into the shift, with isotonic calibration; "
                             "trained 2010-24, checked on 2026-27 (§31)",
                     "coverage": "equal-strength shots on goal, regular season"},
           "by_ixg": sorted(board, key=lambda b: -b["ixg"])[:50],
           "by_ixg60": sorted(q, key=lambda b: -(b["ixg60"] or 0))[:50],
           "by_finishing": sorted(q, key=lambda b: -b["gf_minus_ixg"])[:50],
           "players": stats}
    (WEB / "xg.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"[xg.json] boards: ixg {len(doc['by_ixg'])} | ixg60 {len(doc['by_ixg60'])} "
          f"| finishing {len(doc['by_finishing'])}")

    # ---- 3. rankings by position, both seasons ----
    rapm = {r["nhl_pid"]: r for r in json.loads((WEB / "rapm.json").read_text())["players"]}
    seasons = rankings(ev, mins, {r["nhl_pid"]: r for r in rows if r["nhl_pid"]}, rapm)
    cur = seasons[str(max(FLOORS))]
    (WEB / "rankings.json").write_text(json.dumps(
        {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "model": "GOAT xG v2",
         "passing": PASSING, "seasons": seasons,
         **stamp(cur["through"], "live", max(FLOORS), caveat=(
             "Not rebuilt nightly: the model tables behind the rankings are refreshed by hand, "
             "so this date stands still."))}, separators=(",", ":")))
    print("[rankings] " + " | ".join(f"{v['label']}: {len(v['skaters'])} skaters, {len(v['goalies'])} "
                                     f"goalies, through {v['through']}" for v in seasons.values()))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
