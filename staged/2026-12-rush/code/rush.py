"""Rush input from the full event stream (ledger §27).

For an attempt by team T, look back in the same period for the last event
outside T's offensive zone. `out_gap` is the seconds since then: the puck cannot
have been in the zone longer than that. A stoppage, or a draw in T's offensive
zone, in between means the attempt did not come from that event.
"""
import numpy as np
import pandas as pd

BLUE = 25.0
ATT = ("Shot", "Goal", "Missed Shot")


def attack_signs(ev):
    """(game, period, team) -> +1 or -1, from where its shots are (§8 rule)."""
    s = ev[ev["event"].isin(("Shot", "Goal")) & ev["x"].notna()]
    pos = (s["x"] > 0).groupby([s["game_id"], s["period"], s["event_team_abbr"]]).mean()
    return pd.Series(np.where(pos > .5, 1., -1.), index=pos.index)


def rush_features(ev):
    """`ev`: every event of whole games except line changes, sorted by game,
    period, time, event_idx. One row per attempt: game_id, event_idx, out_gap,
    origin (D/N/none), how, last_type, last_own, last_gap."""
    sign = attack_signs(ev)
    key = pd.MultiIndex.from_frame(ev[["game_id", "period", "event_team_abbr"]])
    sg = sign.reindex(key).to_numpy()
    grp = (ev["game_id"].astype("int64") * 10 + ev["period"].astype("int64")).to_numpy()
    typ = ev["event"].to_numpy(); team = ev["event_team_abbr"].to_numpy(dtype=object)
    t = ev["game_seconds"].to_numpy(float); x = ev["x"].to_numpy(float); idx = ev["event_idx"].to_numpy()
    game = ev["game_id"].to_numpy()
    stop = np.isin(typ, ("Stoppage", "Period Start", "Penalty"))
    draw = typ == "Faceoff"; oppatt = np.isin(typ, ATT); block = typ == "Blocked Shot"
    skip = np.isin(typ, ("Period Start", "Period End", "Game End", "Shootout Complete"))
    rows = []
    for i in np.flatnonzero(np.isin(typ, ATT)):
        T, s = team[i], sg[i]
        if not np.isfinite(s):
            continue
        gap, org, how = np.nan, "none", "none"
        j = i - 1
        while j >= 0 and grp[j] == grp[i] and t[i] - t[j] <= 60:
            if stop[j]:
                break
            if np.isfinite(x[j]):
                nx = x[j] * s
                if nx <= BLUE:
                    own = team[j] == T
                    gap = t[i] - t[j]; org = "D" if nx < -BLUE else "N"
                    how = ("draw" if draw[j] else
                           "turnover" if (typ[j] == "Takeaway" and own) or (typ[j] == "Giveaway" and not own) else
                           "opp_attempt" if (oppatt[j] and not own) or (block[j] and own) else "other")
                    break
                if draw[j]:
                    break
            j -= 1
        k = i - 1
        while k >= 0 and grp[k] == grp[i] and skip[k]:
            k -= 1
        ok = k >= 0 and grp[k] == grp[i]
        rows.append((game[i], idx[i], gap, org, how, typ[k] if ok else "none",
                     float(team[k] == T) if ok and isinstance(team[k], str) else np.nan, t[i] - t[k] if ok else np.nan))
    return pd.DataFrame(rows, columns=["game_id", "event_idx", "out_gap", "origin", "how", "last_type", "last_own", "last_gap"])


def is_rush(f, w):
    return ((f["out_gap"] <= w) & (f["how"] != "draw") & (f["nx"] > BLUE)).astype(float)
