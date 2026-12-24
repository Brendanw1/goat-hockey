"""The old site's method against the published rate, 2025-26. The old site divided regular-season
equal-strength xG by all minutes INCLUDING the playoffs, so its error has two parts. "site" repeats that
method on today's games (the live page also lacked 52 games; "shown" is the page's own number).
Descriptive, added after the §31 verdict. Writes out/site_before.json and out/site_before.csv."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; BF = R / "staged/2026-12-current-season/before"
ids = {p["pid"]: p["nhl_pid"] for p in json.load(open(BF / "players.json"))["players"] if p.get("nhl_pid")}
s = pd.DataFrame(json.load(open(BF / "xg.json"))["players"]); s["nhl_pid"] = s.pid.map(ids)
dup = s[s.nhl_pid.duplicated(keep=False) & s.nhl_pid.notna()]
t = pd.read_csv(H / "out/table_skaters_2025.csv").merge(s[["nhl_pid", "toi_min", "ixg", "attempts"]].dropna().drop_duplicates("nhl_pid"), on="nhl_pid", how="left")
missing = t[t.toi_min.isna()].name.tolist(); t = t[t.toi_min.notna()].copy()
box = pd.read_parquet(R / "hockey_mart/data/mart/box_player_game.parquet", filters=[("season", "=", 2025)]); po = box[box.game_id // 10_000 % 100 == 3].groupby("nhl_pid").toi_s.sum() / 60
t["playoff_min"] = t.nhl_pid.map(po).fillna(0); t["shown"] = t.ixg / t.toi_min * 60; t["site"] = t.L / (t.all_s + t.playoff_min) * 60; t["lost_shots"] = t.shots - t.attempts
for c, r in (("site", "p_site"), ("old", "p_reg")): t[r] = t.groupby("pos")[c].rank(ascending=False, method="min")
t["p_new"] = t.r_mid; t["move"] = t.p_site - t.p_new
G = {**{p: t[t.pos == p] for p in "CLRD"}, "U25": t[t.age < 25], "ALL": t}
out = {"players": len(t), "missing": missing, "two_ids": sorted(set(dup.name)), "with_playoffs": int((t.playoff_min > 5).sum()), "games_added": 1312 - 1260, "groups": {}}
for k, q in G.items():
    po = q.playoff_min > 5
    out["groups"][k] = dict(n=len(q), med_site=q.site.median(), med_new=q.mid.median(), lift=(q.mid / q.site).median() - 1, mean_move=q.move.abs().mean(), max_move=int(q.move.abs().max()), moved10=int((q.move.abs() >= 10).sum()), up=int((q.move > 0).sum()), down=int((q.move < 0).sum()),
        playoff_part=(q.p_site - q.p_reg).abs().mean(), special_part=(q.p_reg - q.p_new).abs().mean(), rank_agree=q.site.corr(q.mid, method="spearman"), move_playoff=q[po].move.mean(), move_none=q[~po].move.mean(), special=q.special.median())
n = pd.read_csv(H / "out/table_skaters_2026.csv")[["nhl_pid", "g60"]].rename(columns={"g60": "next"}); j = t.merge(n, on="nhl_pid"); rng = np.random.default_rng(31); out["forward"] = {}
for k in [*"CLRD", "U25", "ALL"]:
    q = j if k == "ALL" else j[j.age < 25] if k == "U25" else j[j.pos == k]; f = lambda x: x.mid.corr(x.next) - x.site.corr(x.next); dif = [f(q.iloc[rng.integers(0, len(q), len(q))]) for _ in range(2000)]
    out["forward"][k] = dict(n=len(q), site=q.site.corr(q.next), new=q.mid.corr(q.next), ci=np.percentile(dif, [2.5, 97.5]).tolist())
out["shown_check"] = dict(minutes_max_gap=float((t.toi_min - t.all_s - t.playoff_min).abs().max()), corr=float(t.shown.corr(t.site)), median_gap=float((t.shown / t.site - 1).abs().median()), players_missing_shots=int((t.lost_shots > 0).sum()), shots_missing=int(t.lost_shots.sum()))
json.dump(out, open(H / "out/site_before.json", "w"), indent=1, default=float); t.round(4).to_csv(H / "out/site_before.csv", index=False)
if __name__ == "__main__":
    print(json.dumps(out["groups"]["ALL"], default=float))
    for p in "CLRD":
        q = t[t.pos == p]; print(q.nsmallest(12, "p_new")[["name", "age", "site", "mid", "p_site", "p_reg", "p_new", "playoff_min"]].round(2).to_string())
        for x in (q[q.p_new <= 40].nlargest(5, "move"), q[q.p_site <= 40].nsmallest(5, "move")): print([(r["name"], int(r.p_site), int(r.p_new), round(r.special, 2), round(r.playoff_min)) for _, r in x.iterrows()])
