"""Linemates: shared on-ice time from the shifts mart (the RAPM unlock's
first descriptive product).

    python pipeline/build_linemates.py   # -> data/export/web/linemates.json

Per (game, team): one row per skater, one column per second of the game, so a
second counts once however many shift rows cover it. Shared time is the row
product. Players are kept apart by league id, never by name, and goalies are
taken from the box scores, not from today's roster file (ledger §25: the old
version lost 278 skaters who are not in that file and merged the two Elias
Petterssons in Vancouver).
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_id_map import load_map, norm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "hockey_mart" / "data" / "mart"
OUT = ROOT / "hockey_mart" / "data" / "export" / "web"
SEASON = 2025


def fix_name(s: str) -> str:
    """Some shift rows carry UTF-8 names decoded as Latin-1 (SlafkovskÃ½)."""
    try:
        return s.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        try:
            return s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return s


def page_key(s: str) -> str:
    """The lookup key players/[pid]/page.tsx builds from a player's name."""
    for ch in ".-":
        s = s.lower().replace(ch, " ")
    return " ".join(s.split())


def main() -> None:
    df = pd.read_parquet(MART / "shifts.parquet",
                         filters=[("game_id", ">=", SEASON * 1_000_000), ("game_id", "<", (SEASON + 1) * 1_000_000)])
    df = df[df["pid"].notna()].astype({"pid": int, "period": int})
    box = pd.read_parquet(MART / "box_player_game.parquet", filters=[("season", "==", SEASON)],
                          columns=["nhl_pid", "pos", "is_goalie"])
    goalies = set(box.loc[box["is_goalie"].astype(bool), "nhl_pid"].astype(int))
    pos = box.groupby("nhl_pid")["pos"].agg(lambda s: s.mode().iloc[0] if s.notna().any() else None).to_dict()
    sk = df[~df["pid"].isin(goalies)]

    name = {p: norm(fix_name(n)) for p, n in sk.groupby("pid")["name"].first().items()}
    seen = defaultdict(list)
    for p, n in name.items():
        seen[n].append(p)
    label = {p: n if len(seen[n]) == 1 else f"{n} ({(pos.get(p) or '?').lower()})" for p, n in name.items()}

    pair, toi, team_s = defaultdict(int), defaultdict(lambda: defaultdict(int)), defaultdict(lambda: defaultdict(int))
    for (_, team), g in sk.groupby(["game_id", "team"]):
        who = np.sort(g["pid"].unique())
        on = np.zeros((len(who), int(g["period"].max()) * 1200), np.int32)
        for i, per, a, b in zip(np.searchsorted(who, g["pid"]), g["period"], g["start_s"], g["end_s"]):
            on[i, (per - 1) * 1200 + int(a):(per - 1) * 1200 + min(int(b), 1200)] = 1
        shared = on @ on.T
        for i, j in zip(*np.nonzero(np.triu(shared, 1))):
            pair[(team, int(who[i]), int(who[j]))] += int(shared[i, j])
        by_period = on.reshape(len(who), -1, 1200).sum(axis=2)
        for i, p in enumerate(who):
            team_s[int(p)][team] += int(shared[i, i])
            for k in np.flatnonzero(by_period[i]):
                toi[int(p)][int(k) + 1] += int(by_period[i, k])

    teams_doc, mates = defaultdict(list), defaultdict(lambda: defaultdict(int))
    for (team, a, b), sec in pair.items():
        mates[a][b] += sec
        mates[b][a] += sec
        if sec >= 300:                    # ≥ 5 shared minutes to matter
            x, y = sorted((label[a], label[b]))
            teams_doc[team].append({"a": x, "b": y, "toi_min": round(sec / 60, 1)})
    for team in teams_doc:
        teams_doc[team].sort(key=lambda x: -x["toi_min"])
        teams_doc[team] = teams_doc[team][:60]

    idmap = load_map()
    site = {r["pid"]: r for r in json.loads((OUT / "players.json").read_text())["players"] if r["pid"] is not None}
    # The map matches some players by initial and surname, so two men can claim
    # one page (the Slavins). A full-name match, split by position when a name
    # is shared (the Petterssons), overrides it; a claim still shared is dropped.
    group = lambda c: {"D": "D", "G": "G"}.get(str(c)[:1], "F")  # noqa: E731
    exact = {}
    for page, r in site.items():
        hit = [p for p in toi if name[p] == norm(r["name"])]
        if len(hit) > 1:
            hit = [p for p in hit if group(pos.get(p)) == group(r["pos"])]
        if len(hit) == 1:
            exact.setdefault(hit[0], []).append(page)
    exact = {p: pages[0] for p, pages in exact.items() if len(pages) == 1}
    taken = set(exact.values())
    idmap = {**{p: g for p, g in idmap.items() if p in toi and g not in taken}, **exact}
    claims = Counter(idmap.values())
    idmap = {p: g for p, g in idmap.items() if claims[g] == 1}
    players_doc, by_pid = {}, {}
    for p, per in toi.items():
        row = {
            "pid": idmap.get(p), "team": max(team_s[p], key=team_s[p].get),
            "toi_by_period": {f"p{k}": round(v / 60, 1) for k, v in sorted(per.items())},
            "linemates": [{"name": label[m], "toi_min": round(s / 60, 1)}
                          for m, s in sorted(mates[p].items(), key=lambda kv: -kv[1])[:6]],
        }
        if row["pid"] is not None:
            by_pid[str(row["pid"])] = row
        if len(seen[name[p]]) == 1:       # a shared name cannot be looked up by name
            players_doc[page_key(site[row["pid"]]["name"]) if row["pid"] in site else name[p]] = row

    doc = {
        "season": "2025-26 (complete, incl. playoffs)",
        "method": "Shared on-ice time per second of play, all situations, from league shift charts; "
                  "goalies excluded; pairs ≥ 5 shared minutes.",
        "teams": dict(sorted(teams_doc.items())),
        "players": players_doc,
        "by_pid": by_pid,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "linemates.json").write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False))
    print(f"linemates.json: {len(teams_doc)} teams, {sum(map(len, teams_doc.values()))} pair entries, "
          f"{len(players_doc)} players by name, {len(by_pid)} by page id")


if __name__ == "__main__":
    main()
