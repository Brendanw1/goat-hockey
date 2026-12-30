"""Period behavior from team_period_stats (§4).

    python pipeline/build_periods.py          # judge gates + bake periods.json

Reads data/raw/team_periods_{2010..2021}.pages.jsonl (the §4 window —
complete receipts only; the chain may still be writing later seasons).
REG periods 1-3 only. Joins both teams' rows per (game_id, period) to get
period goal differential. Outputs the §4 verdict + data/export/web/periods.json.
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rawio import lines as raw_lines  # noqa: E402
from build_games_mart import LEAGUE_FROM, league_games, league_periods  # noqa: E402
from docstamp import stamp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "hockey_mart" / "data" / "raw"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
STATE = ROOT / "hockey_mart" / "nhl_state.db"


def receipt_ok_seasons() -> list[int]:
    """Seasons whose team_periods pull is receipt-ok (complete), 2010+.
    Self-extends as the harvest chain lands them; §4's judged window stays
    2010-2021 in the ledger, later seasons extend the descriptive bake."""
    import sqlite3
    con = sqlite3.connect(STATE)
    keys = [r[0] for r in con.execute(
        "SELECT key FROM receipts WHERE step='team_periods' AND status='ok'")]
    con.close()
    return sorted(int(k.split("_")[-1]) for k in keys if k.startswith("team_periods_"))


def load() -> pd.DataFrame:
    seasons = receipt_ok_seasons()
    rows = []
    for season in seasons:
        f = RAW / f"team_periods_{season}.pages.jsonl"
        for line in raw_lines(f):
            r = json.loads(line)
            if r["period_type"] != "REG" or r["period"] > 3:
                continue
            rows.append({
                "game_id": r["game_id"], "season": season, "period": r["period"],
                "team": r["team"]["tricode"], "team_id": r["team"]["id"],
                "goals": r["goals"], "sog": r["shots_on_goal"],
                "missed": r["missed_shots"], "blocked_att": r["blocked_shot_attempts"],
            })
    df = pd.DataFrame(rows)
    # the season in progress: league game stats, not the pull that stopped on 11-14
    names = df.drop_duplicates("team_id", keep="last").set_index("team_id")["team"]
    live = league_periods(LEAGUE_FROM)
    live["team"] = live["team_id"].map(names)
    df = pd.concat([df[df["season"] < LEAGUE_FROM], live], ignore_index=True)
    # Utah changed id with its 2025 name (58 -> 114); one club, one row
    df["team_id"] = df["team_id"].replace(58, 114)
    return df


def main() -> int:
    seasons = sorted({*receipt_ok_seasons(), LEAGUE_FROM})
    df = load()
    n_games = df["game_id"].nunique()

    # opponent goals per (game, period): self-join on game+period, then keep
    # the cross rows (team_id != opp_id) — the rename does NOT change what the
    # id means, so keying on it directly self-matches (the §4 first-run bug).
    mirror = df[["game_id", "period", "team_id", "goals"]].rename(
        columns={"team_id": "opp_id", "goals": "opp_goals"})
    df = df.merge(mirror, on=["game_id", "period"], how="left")
    df = df[df["team_id"] != df["opp_id"]]
    df["gd"] = df["goals"] - df["opp_goals"]

    rates = df.groupby("period").agg(
        gpg_team=("goals", "mean"), sog=("sog", "mean"),
        fenwick_tries=("sog", lambda s: None)).drop(columns=["fenwick_tries"])
    g1, g2, g3 = rates["gpg_team"].tolist()
    s1, s2, s3 = rates["sog"].tolist()

    ok_a = (g1 < g2 < g3) and (0.70 <= g1 <= 0.95)
    ok_b = (s1 < s2 < s3) and (8.0 <= s1 <= 10.5)
    ok_c = (g3 - g1) > (g2 - g1)

    # per-team period splits (pooled 2010-2021)
    team_splits = df.groupby(["team_id", "team", "period"]).agg(
        games=("game_id", "nunique"), goals=("goals", "sum"), gd=("gd", "sum")).reset_index()
    team_rows = []
    for (tid, tri), grp in team_splits.groupby(["team_id", "team"]):
        g = grp.set_index("period")
        row = {"team": tri, "id": int(tid)}
        for p in (1, 2, 3):
            r = g.loc[p]
            row[f"p{p}_gd"] = int(r["gd"])
            row[f"p{p}_gd_pg"] = round(float(r["gd"]) / float(r["games"]), 2)
            row[f"p{p}_g_pg"] = round(float(r["goals"]) / float(r["games"]), 2)
        team_rows.append(row)
    team_rows.sort(key=lambda x: -x["p1_gd_pg"])

    # per-season period rates (is the P3 push growing?)
    season_rates = df.groupby(["season", "period"]).agg(
        gpg_team=("goals", "mean"), sog=("sog", "mean")).reset_index()
    season_rows = []
    for s, grp in season_rates.groupby("season"):
        d = {"season": int(s)}
        for _, r in grp.iterrows():
            d[f"p{int(r['period'])}_g"] = round(float(r["gpg_team"]), 2)
            d[f"p{int(r['period'])}_s"] = round(float(r["sog"]), 1)
        season_rows.append(d)
    season_rows.sort(key=lambda x: x["season"])

    win_label = f"{min(seasons)}-{max(seasons)}" if seasons else "none"
    doc = {
        "window": {"seasons": win_label, "games": int(n_games)},
        "league": {"p1_g": round(g1, 2), "p2_g": round(g2, 2), "p3_g": round(g3, 2),
                   "p1_s": round(s1, 1), "p2_s": round(s2, 1), "p3_s": round(s3, 1)},
        "teams": team_rows,
        "seasons": season_rows,
        "validation": {
            "gate": "§4 period shape (2010-21): goals P1<P2≤P3 PASS; P3 push>P2 lift PASS; "
                    "shot ramp REFUTED — P2 is the volume peak, P3 dips below P1 (10/12 "
                    "seasons; lead-protection). See RESULTS-HOCKEY §4.",
        },
        # seasons before the one in progress are complete; its games are the document's date
        **stamp(league_games(LEAGUE_FROM)["game_date"].max(), "live"),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "periods.json").write_text(json.dumps(doc, separators=(",", ":")))

    print(f"window: {min(seasons)}-{max(seasons)} ({len(seasons)} seasons), {n_games:,} games")
    print(f"team-goals/period: P1={g1:.2f} P2={g2:.2f} P3={g3:.2f}")
    print(f"team-SOG/period:   P1={s1:.1f} P2={s2:.1f} P3={s3:.1f}")
    print(f"lifts: P2-P1={g2-g1:+.2f} P3-P1={g3-g1:+.2f}")
    print(f"§4(a) goals monotonic + P1 band: {'PASS' if ok_a else 'FAIL'}")
    print(f"§4(b) SOG monotonic + P1 band:   {'PASS' if ok_b else 'FAIL'}")
    print(f"§4(c) P3 push > P2 lift:         {'PASS' if ok_c else 'FAIL'}")
    # exit code = artifact health (did the bake write), NOT gate verdicts —
    # §4(b) is a standing REFUTED read and must not fail the nightly refresh.
    # Gate re-judgment happens in the ledger (§4b rerun), not via exit codes.
    return 0 if (OUT / "periods.json").exists() else 1


if __name__ == "__main__":
    sys.exit(main())
