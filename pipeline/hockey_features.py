"""§11 v6.5 shared feature surface — single source for build_xg_v65.py and
build_rapm_v6.py (the two must see identical features; importing one builder
makes divergence impossible).

Extends the frozen §10 v1 set with the pre-registered F1/F2/F3:
  F1 flurry_position — chain of consecutive same-team on-net attempts each
     ≤3s apart (OD4 window); position capped at 4. Reproduction anchor
     (2025-26): goal rate 10.5%→17.1%→19.7%→42.9%, n=63.7K/6.0K/0.9K/0.2K.
  F2 puck_travel_ft — distance from the last coord-bearing same-period
     event of ANY type to the shot. Anchor (2025-26): 15.6%→10.2% goal
     rate (≤10ft vs >50ft).
  F3 rush_v2 — backward scan within a 4s window: last possession-start
     (Takeaway or faceoff-win) by the shooting team in attack-relative
     nx ≤ +25 (own D/neutral), all intervening events by the shooting team
     (any opposing/stoppage event breaks it).
  F4 time_into_shift_s — shooter's active shift at the attempt, period-
     elapsed clocks both sides (§11 corrected probe: +87.9% 0-20s → −92.5%
     60-90s, monotone). Computable for all 16 seasons since the shifts
     backfill completed 2026-11-19; probe tool = probe_f4_shiftclock.py.
  F5 one_timer — DROPPED (0 mentions in 70,924 descriptions; §11 rule).

Base v1 features are computed on the Shot/Goal/Missed frame EXACTLY as
build_xg_model.py did (prev-gap semantics incl. "Missed Shot" in prev_event
must not drift); F2/F3 come from the full event stream.
"""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# The corrected play-by-play (2026-12-24): every file named by the season END year,
# as the game ids inside confirm. The older folder beside it had 2014-2018 each
# holding the season after the one they were named for (ledger §25, dictionary
# hazard 16) and a different external xg column. Never mix the two.
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl-v2"
MART = ROOT / "hockey_mart" / "data" / "mart"
SEASON_FILES = [(y, f"play_by_play_{y + 1}.parquet") for y in range(2010, 2026)]  # end-year names (hazard #5)
REBOUND_S = 3
RUSH_S = 4.0
RUSH_NX_MAX = 25.0  # attack-relative: own blue line at -25, offensive blue at +25

ERA = lambda y: "post-lockout" if y <= 2016 else "modern"


def load_season(y, columns):
    """One season's events. The file name is not trusted: 2014-2018 once held
    the season after the one they were named for (ledger §25). Line-change rows
    are dropped; the older files had no game id on them, so nothing used them."""
    f = EXT / f"play_by_play_{y + 1}.parquet"
    have = set(pq.ParquetFile(f).schema.names)
    d = pq.read_table(f, columns=[c for c in dict.fromkeys([*columns, "event", "game_id"]) if c in have]).to_pandas()
    d = d[d["event"] != "Change"].reset_index(drop=True)
    inside = set((d["game_id"].astype("int64") // 1_000_000).unique())
    if inside != {y}:
        raise SystemExit(f"{f.name}: expected season {y}, found {sorted(inside)}")
    d["season"] = y
    return d


def build_all(verbose=True):
    """Returns the Shot/Goal/Missed EV frame with every v1 + v6.5 feature
    plus the columns RAPM v6 needs (on-ice ids, scores)."""
    keep = ["event", "event_idx", "secondary_type", "reason", "period", "period_type",
            "period_time", "game_seconds", "game_id", "home_abbr", "away_abbr",
            "event_team_abbr", "home_skaters", "away_skaters", "home_score", "away_score",
            "home_goalie_in", "away_goalie_in", "x", "y", "event_player_1_id",
            "event_player_1_name", *[f"{s}_on_{i}_id" for s in ("home", "away") for i in range(1, 8)]]
    frames = []
    for y, fname in SEASON_FILES:
        d = load_season(y, keep)
        frames.append(d)
        if verbose:
            print(f"  loaded {fname} ({y}-{y + 1}): {len(d):,} events", flush=True)
    ev = pd.concat(frames, ignore_index=True)
    del frames
    ev = ev.sort_values(["game_id", "period", "game_seconds", "event_idx"]).reset_index(drop=True)

    # §8 direction votes from Shot/Goal rows (frozen v1 spec)
    shots_all = ev[ev["event"].isin(("Shot", "Goal")) & ev["x"].notna()]
    vc = (shots_all.assign(sgn=np.sign(shots_all["x"]))
          .groupby(["game_id", "period", "event_team_abbr"])["sgn"]
          .agg(lambda s: 1.0 if (s > 0).mean() > 0.5 else -1.0)).to_dict()
    ev["attack_sign"] = [vc.get((g, p, t), 1.0) for g, p, t in
                         zip(ev["game_id"], ev["period"], ev["event_team_abbr"])]
    ev["nx"] = ev["x"] * ev["attack_sign"]
    ev["ny"] = ev["y"] * ev["attack_sign"]

    # ---- F2 + F3 from the full stream (before any filtering) ----
    ev = _f2_puck_travel(ev)
    ev["rush_v2"] = _f3_rush(ev)

    # ---- F1 flurry chain on the ALL-STRENGTHS on-net frame (anchor
    # definition; positions carry into the EV training rows below) ----
    onnet_all = ev["event"].isin(("Shot", "Goal"))
    sub = ev[onnet_all]
    gap = sub.groupby(["game_id", "event_team_abbr"], sort=False)["game_seconds"].diff()
    new_chain = (gap.isna() | (gap > REBOUND_S)).to_numpy()
    chain_id = np.cumsum(new_chain)
    chain_len = pd.Series(np.arange(len(sub))).groupby(chain_id).cumcount().to_numpy() + 1
    ev["flurry_pos"] = 0
    ev.loc[onnet_all, "flurry_pos"] = np.minimum(chain_len, 4)

    # ---- base frame exactly as v1: Shot/Goal/Missed, EV, dist sanity ----
    base = ev[ev["event"].isin(("Shot", "Goal", "Missed Shot"))].copy()
    del ev
    base = base[base["period_type"] != "SO"]
    base = base[base["home_skaters"].fillna(5) == base["away_skaters"].fillna(5)]
    base["dist"] = np.hypot(89 - base["nx"], base["ny"])
    base["angle"] = np.degrees(np.arctan2(base["ny"].abs(), 89 - base["nx"]))
    base = base[base["dist"] <= 105].reset_index(drop=True)

    # v1 feature semantics (prev gap within game+team on THIS frame)
    base["prev_gap_s"] = base.groupby(["game_id", "event_team_abbr"])["game_seconds"].diff()
    base["rebound"] = ((base["prev_gap_s"] <= REBOUND_S) &
                       base.groupby(["game_id", "event_team_abbr"])["event"].shift(1)
                       .isin(("Shot", "Goal"))).astype(float)
    base["prev_event"] = base.groupby(["game_id", "event_team_abbr"])["event"].shift(1).fillna("none")
    base["time_since_prev"] = base["prev_gap_s"].fillna(60.0).clip(upper=60)
    base["empty_net"] = np.where(base["event_team_abbr"] == base["home_abbr"],
                                 1 - base["home_goalie_in"].fillna(1),
                                 1 - base["away_goalie_in"].fillna(1))
    uneven = (base["home_skaters"] != base["away_skaters"]).to_numpy()
    base["is_pp"] = (uneven & np.where(base["event_team_abbr"] == base["home_abbr"],
                                       base["home_skaters"].to_numpy() > base["away_skaters"].to_numpy(),
                                       base["away_skaters"].to_numpy() > base["home_skaters"].to_numpy())).astype(float)
    base["is_sh"] = (uneven & (base["is_pp"] == 0)).astype(float)
    base["strength"] = np.where(base["is_pp"] == 1, "PP", np.where(base["is_sh"] == 1, "SH", "EV"))
    base["shot_type"] = base["secondary_type"].fillna("unk")
    base["era"] = base["season"].map(ERA)

    # flurry_pos inherited from the pre-filter chain (all-strengths anchors)
    base["flurry_pos"] = base["flurry_pos"].astype(int)
    base["target"] = (base["event"] == "Goal").astype(float)

    # ---- F4 time_into_shift_s (shooter's active shift; BOTH clocks
    # period-elapsed — the §11 corrected-probe convention; 16-season
    # coverage since the shifts backfill completed 2026-11-19) ----
    base = _f4_time_into_shift(base, verbose)
    return base


def _to_s(mmss):
    try:
        mm, ss = str(mmss).split(":")
        return int(mm) * 60 + int(ss)
    except Exception:
        return np.nan


def _f4_time_into_shift(base, verbose=True):
    sh = pd.read_parquet(MART / "shifts.parquet",
                         columns=["game_id", "period", "pid", "start_s", "end_s"])
    sh = sh[sh["pid"].notna()]
    sh["pid"] = sh["pid"].astype("int64")
    b = base[base["event_player_1_id"].notna()].copy()
    b["pid"] = b["event_player_1_id"].astype("int64")
    b["_t"] = b["period_time"].map(_to_s)
    b = b[b["_t"].notna()]
    b["_t"] = b["_t"].astype("int64")
    m = b[["_t", "pid", "game_id", "period"]].merge(
        sh, on=["game_id", "period", "pid"], how="left")
    # INCLUSIVE end: a goal marker ends the scorer's recorded shift AT the
    # goal second — strict t<end excluded exactly the goal rows and made
    # tis-missingness a label leak (§12 correction 2026-11-20: suite val
    # AUC 0.9362 → 0.7411 without the feature; 2998/3000 uncovered goals
    # had shift end == goal second exactly).
    cov = m[(m["start_s"] <= m["_t"]) & (m["_t"] <= m["end_s"])]
    tis = dict(zip(zip(cov["game_id"], cov["period"], cov["pid"], cov["_t"]),
                   cov["_t"] - cov["start_s"]))
    base["time_into_shift_s"] = [
        tis.get((g, p, i, t), np.nan) for g, p, i, t in
        zip(base["game_id"], base["period"],
            pd.to_numeric(base["event_player_1_id"], errors="coerce"),
            base["period_time"].map(_to_s))]
    if verbose:
        n_shot = int(base["event"].isin(("Shot", "Goal")).sum())
        n_cov = int(base.loc[base["event"].isin(("Shot", "Goal")),
                             "time_into_shift_s"].notna().sum())
        print(f"[F4] time_into_shift matched on {n_cov:,}/{n_shot:,} on-net rows "
              f"({n_cov / max(n_shot, 1):.1%}) across 16 seasons", flush=True)
    return base


def _f2_puck_travel(ev):
    """Distance (ft) from the last same-period coord-bearing event of ANY
    type to this event; NaN when none."""
    same_period = (ev["game_id"] == ev["game_id"].shift(1)) & (ev["period"] == ev["period"].shift(1))
    prev_xy = (ev["x"].notna() & ev["y"].notna()).shift(1).fillna(False)
    dx = ev["x"] - ev["x"].shift(1)
    dy = ev["y"] - ev["y"].shift(1)
    ev["puck_travel_ft"] = np.where(same_period & prev_xy, np.hypot(dx, dy), np.nan)
    return ev


def _f3_rush(ev):
    """Backward scan per game, per shot: within RUSH_S, same period, stop at
    the first event not by the shooting team; a possession-start (Takeaway or
    Faceoff-win) by the shooting team with nx ≤ RUSH_NX_MAX found before that
    stop → rush_v2 = 1."""
    ev_sorted = ev.sort_values(["game_id", "period", "game_seconds", "event_idx"]).reset_index(drop=True)
    g = ev_sorted["game_id"].to_numpy()
    per = ev_sorted["period"].to_numpy()
    t = ev_sorted["game_seconds"].to_numpy()
    team = ev_sorted["event_team_abbr"].to_numpy()
    nx = ev_sorted["nx"].to_numpy()
    evt = ev_sorted["event"].to_numpy()
    pstart = np.isin(evt, ("Takeaway", "Faceoff"))
    is_shot = np.isin(evt, ("Shot", "Goal"))
    out = np.zeros(len(ev_sorted), dtype=np.int8)
    bounds = np.flatnonzero(np.diff(g, prepend=g[0]))
    starts = np.concatenate(([0], bounds))
    ends = np.concatenate((bounds, [len(ev_sorted)]))
    for s, e in zip(starts, ends):
        tp, tt, tteam, tnx, tps = per[s:e], t[s:e], team[s:e], nx[s:e], pstart[s:e]
        for i in np.flatnonzero(is_shot[s:e]):
            T = tteam[i]
            j = i - 1
            while j >= 0 and tp[j] == tp[i] and (tt[i] - tt[j]) <= RUSH_S:
                if tteam[j] != T:
                    break
                if tps[j] and not np.isnan(tnx[j]) and tnx[j] <= RUSH_NX_MAX:
                    out[s + i] = 1
                    break
                j -= 1
    # return in caller's row order (ev_sorted IS the caller's order: same sort keys)
    return out


def reproduction_checks(base, season=2025):
    """F1/F2/F3 anchors from the §11 registration (2025-26). Printed, not
    gated: they verify implementation matches the registered examinations."""
    s = base[(base["season"] == season) & base["event"].isin(("Shot", "Goal"))]
    print(f"[repro] season {season}-{season + 1}: {len(s):,} on-net EV rows")
    pos = s.groupby("flurry_pos")["target"].agg(["mean", "size"])
    print("[repro] F1 flurry position goal rates:")
    print(pos.round(4).to_string())
    pt = s["puck_travel_ft"]
    for lab, m in {"<=10ft": pt <= 10, "10-30ft": (pt > 10) & (pt <= 30),
                   "30-50ft": (pt > 30) & (pt <= 50), ">50ft": pt > 50}.items():
        r = s[m]["target"]
        print(f"[repro] F2 {lab}: {r.mean():.3f} goal rate (n={int(m.sum()):,})")
    print(f"[repro] F3 rush_v2 rate: {s['rush_v2'].mean():.4f} "
          f"(goal rate rush {s[s['rush_v2'] == 1]['target'].mean():.3f} vs "
          f"other {s[s['rush_v2'] == 0]['target'].mean():.3f})")


if __name__ == "__main__":
    base = build_all()
    reproduction_checks(base)
    # The v1 scorer as a column (dictionary hazard 17): four scripts read it, and a
    # rebuilt mart used to lose it. The scorer is `build_rapm_diag.response_v1`.
    from build_rapm_diag import response_v1  # noqa: E402
    base["xg_v1"] = response_v1(base)
    MART.mkdir(parents=True, exist_ok=True)
    # Written beside the live table and renamed into place, so an interrupted build
    # cannot leave a half-written table where the live one was.
    tmp = MART / "xg_features_v65.parquet.tmp"
    base.to_parquet(tmp, index=False)
    tmp.replace(MART / "xg_features_v65.parquet")
    onnet = base["event"].isin(("Shot", "Goal"))
    print(f"saved mart: {len(base):,} rows ({int(onnet.sum()):,} on-net train rows), "
          f"{len(base.columns)} columns")
