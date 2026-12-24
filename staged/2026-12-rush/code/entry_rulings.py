"""Brendan's entry rulings on the ten hand-tagged games: what each touches."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; REPO = H.parents[2]; FIX = REPO/"staged/2026-12-season-fix"; sys.path.insert(0, str(FIX/"code"))
src = (FIX/"code/entry_errors.py").read_text().split("full=d.Event")[0].replace("H=Path(__file__).resolve().parent", "H=FIX/'code'"); exec(src)
H = Path(__file__).resolve().parent
d = d.sort_values(["g", "Period", "t"], kind="stable").reset_index(drop=True)
e = d.Event.to_numpy(); t = d.t.to_numpy(float); hm = d.home.to_numpy(); key = (d.g*10+d.Period).to_numpy(); go = d.Player_Id.astype(str).eq("Go").to_numpy()
who = d.Player_Id.astype(str).to_numpy(); typ = d.Detail_1.to_numpy(); touch = np.isin(e, ["Play", "Puck Recovery", "Incomplete Play", "Takeaway", "Dump In/Out", "Shot", "Goal"])
rows = []
for i in np.flatnonzero(e == "Zone Entry"):
    # next touch after the entry that is not the entry's own same-second record
    goalie = False
    for j in range(i+1, len(d)):
        if key[j] != key[i] or t[j]-t[i] > 10: break
        if touch[j] and not (hm[j] == hm[i] and who[j] == who[i] and t[j] == t[i]):
            goalie = go[j] and hm[j] != hm[i]; break
    w = [j for j in range(max(0, i-8), min(len(d), i+9)) if key[j] == key[i] and t[j] == t[i] and hm[j] == hm[i] and who[j] == who[i] and e[j] == "Dump In/Out"]
    f = [j for j in range(i+1, min(len(d), i+80)) if key[j] == key[i] and t[j]-t[i] <= 15 and hm[j] == hm[i] and e[j] in ("Shot", "Goal")]
    rows.append((d.g[i], hm[i], typ[i], goalie, bool(w), bool(f)))
r = pd.DataFrame(rows, columns=["g", "home", "type", "goalie", "dump_same_s", "shot15"])
print(pd.crosstab(r.type, [r.goalie, r.dump_same_s])); G = r.goalie & (r.type == "Dumped"); S = r.dump_same_s & (r.type != "Dumped"); n = len(r); o = {"entries": n, "dump_ins": int((r.type == "Dumped").sum()), "played_by_goalie": int(G.sum()), "goalie_shot15": float(r.shot15[G].mean()), "carried_and_dumped_same_second": int(S.sum()), "both_shot15": float(r.shot15[S].mean())}
c = r.type == "Carried"; su = ~G
def view(lab, keep, carry): o[lab] = {"successful_entries": int(keep.sum()), "carried_share": float(carry[keep].mean()), "shot15_all": float(r.shot15[keep].mean()), "shot15_carried": float(r.shot15[keep & carry].mean()), "shot15_dumped": float(r.shot15[keep & (r.type == "Dumped")].mean())}
view("as_tagged", pd.Series(True, r.index), c); view("ruling1", su, c); view("ruling1_both_taken_out_of_carries", su, c & ~S); view("ruling1_both_as_dumps", su & ~S, c)
o["success_rate_if_failed"] = float(1-G.mean()); a = r.groupby(["g", "home"]).size(); b = r[su].groupby(["g", "home"]).size(); o["team_game_rank_corr_before_after"] = float(a.corr(b, method="spearman")); o["per_team_game"] = [float(a.mean()), float(b.mean())]
gs = G.groupby([r.g, r.home]).mean(); o["goalie_played_share_range"] = [float(gs.min()), float(gs.max())]
print(json.dumps(o, indent=1)); json.dump(o, open(H.parent/"out/entry_rulings.json", "w"), indent=1)
