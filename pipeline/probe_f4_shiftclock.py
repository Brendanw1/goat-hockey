"""§11 F4 corrected probe: time-into-shift effect on EV on-net shot goal
rate, 2025-26. Fix vs the invalidated probe: shooter's shift looked up by
(game, period, pid) against period-ELAPSED clocks on BOTH sides (shiftcharts
start/end are period-elapsed; period_time is period-elapsed — hazard #4 mix
eliminated).

Lock rule (registered): bands deviating ≥ ±10% from baseline in a monotone
or U-shaped pattern → F4 locks (feature inclusion still gated on shifts
data coverage for training seasons).

    python pipeline/probe_f4_shiftclock.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "hockey_mart" / "data" / "external" / "fastRhockey-nhl"
MART = ROOT / "hockey_mart" / "data" / "mart"
BANDS = [(0, 20), (20, 40), (40, 60), (60, 90), (90, 10_000)]


def to_s(mmss):
    try:
        mm, ss = str(mmss).split(":")
        return int(mm) * 60 + int(ss)
    except Exception:
        return np.nan


def main():
    d = pq.read_table(EXT / "play_by_play_2026.parquet").to_pandas()  # 2025-26
    d = d[["event", "period", "period_type", "period_time", "game_id",
           "event_player_1_id", "home_skaters", "away_skaters"]]
    d = d[(d["event"].isin(("Shot", "Goal"))) & (d["period_type"] != "SO")
          & (d["home_skaters"].fillna(5) == d["away_skaters"].fillna(5))
          & d["event_player_1_id"].notna()].copy()
    d["pid"] = d["event_player_1_id"].astype(int)
    d["t_s"] = d["period_time"].map(to_s)

    sh = pd.read_parquet(MART / "shifts.parquet")
    sh = sh[sh["pid"].notna()][["game_id", "period", "pid", "start_s", "end_s"]].copy()
    sh["pid"] = sh["pid"].astype(int)

    m = d.merge(sh, on=["game_id", "period", "pid"], how="left")
    m = m[m["t_s"].notna() & m["start_s"].notna()
          & (m["t_s"] >= m["start_s"]) & (m["t_s"] <= m["end_s"])].copy()
    m["tis"] = m["t_s"] - m["start_s"]
    print(f"matched {len(m):,} of {len(d):,} EV on-net shots to an active shooter shift "
          f"({len(m) / len(d):.1%})")

    base = m["event"].eq("Goal").mean()
    rows = []
    mid = []
    for lo, hi in BANDS:
        b = m[(m["tis"] >= lo) & (m["tis"] < hi)]
        if len(b) < 300:
            continue
        rows.append((f"{lo}-{min(hi, 999)}s", len(b), b["event"].eq("Goal").mean()))
        mid.append((lo + hi) / 2 if hi < 10_000 else 105)
    print(f"baseline goal rate (matched rows): {base:.4f}")
    print(f"{'band':>9} {'n':>7} {'rate':>7} {'vs base':>8}")
    for lab, n, r in rows:
        print(f"{lab:>9} {n:>7,} {r:>7.4f} {(r / base - 1) * 100:>+7.1f}%")

    rates = np.array([r for _, _, r in rows])
    mids = np.array(mid, float)
    eff = rates / base - 1
    lock_eff = bool(np.any(np.abs(eff) >= 0.10))
    mono = float(spearmanr(np.arange(len(rates)), rates).statistic)
    quad = np.polyfit(mids, rates, 2)
    vertex = -quad[1] / (2 * quad[0]) if quad[0] != 0 else np.nan
    u_shape = bool(quad[0] > 0 and 25 <= vertex <= 110)
    shape = ("monotone" if abs(mono) >= 0.8 else ("U-shaped" if u_shape else "none"))
    lock = lock_eff and shape != "none"
    print(f"\nmax |effect| {np.abs(eff).max() * 100:.1f}% (need ≥10%) | "
          f"spearman {mono:.2f} | quad coef {quad[0]:.2e} vertex {vertex:.0f}s | shape: {shape}")
    print(f"F4 LOCK: {'YES' if lock else 'NO'} "
          f"(feature inclusion still requires training-season shifts coverage)")


if __name__ == "__main__":
    main()
