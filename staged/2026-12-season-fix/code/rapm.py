"""Shared machinery for Parts A and B: stints -> two-team ridge.

Rates are fitted with exposure weights. For counts y over exposure h, weighted
ridge needs only X'HX and X'y, so everything is kept as normal equations that
add up over games. Held-out error is b'Gb - 2b'(X'y), up to a constant that is
the same for every model.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve

DATA = Path(__file__).resolve().parent.parent / "data"
WIN = {"U1": (2010, 2011, 2012), "U2": (2013, 2014, 2015), "U3": (2016, 2017, 2018), "U4": (2019, 2020, 2021)}
NEXT = {"U1": 2013, "U2": 2016, "U3": 2019, "U4": 2022}
GRID = [3., 10., 30., 100., 300., 1000., 3000.]


def load(seasons):
    S = pd.concat([pd.read_parquet(DATA / f"stints_{s}.parquet") for s in seasons], ignore_index=True)
    return S


def index(S):
    sk = np.unique(S[[f"{c}{j}" for c in "ha" for j in range(5)]].to_numpy())
    gl = np.unique(S[["hg", "ag"]].to_numpy())
    return sk, gl


def rows(S, sk, gl, seasons, exposure=None, count=None, goalies=True):
    """Two rows per stint. exposure(att) and count(att) take 'h' or 'a' for the
    attacking side and return arrays. Returns X, hours, y."""
    n, ns, ng = len(S), len(sk), len(gl)
    f0 = 2 * ns + ng
    seas = {s: i for i, s in enumerate(seasons)}
    k = 1 + 1 + 4 + 2 + 3 + len(seasons) - 1
    Xs, hs, ys = [], [], []
    dur = S.dur.to_numpy(float)
    for att, dfn, sg in (("h", "a", 1), ("a", "h", -1)):
        r, c, v = [], [], []
        ar = np.arange(n)

        def add(col, val=None, m=None):
            m = ar if m is None else np.where(m)[0]
            r.append(m)
            c.append(np.broadcast_to(col, len(m)) if np.isscalar(col) else col[m])
            v.append(np.ones(len(m)) if val is None else val[m])
        for j in range(5):
            add(np.searchsorted(sk, S[f"{att}{j}"].to_numpy()))
            add(ns + np.searchsorted(sk, S[f"{dfn}{j}"].to_numpy()))
        if goalies:
            add(2 * ns + np.searchsorted(gl, S[f"{dfn}g"].to_numpy()))
        add(f0)
        if sg == 1:
            add(f0 + 1)
        lead = np.clip(S.lead.to_numpy() * sg, -2, 2)
        for i, L in enumerate((-2, -1, 1, 2)):
            add(f0 + 2 + i, m=lead == L)
        per = S.start.to_numpy() // 1200
        add(f0 + 6, m=per == 1)
        add(f0 + 7, m=per == 2)
        oz, dz = ("fo_zo", "fo_zd") if sg == 1 else ("fo_zd", "fo_zo")
        for i, z in enumerate((oz, dz, "fo_zn")):
            fz = S[z].to_numpy() / dur
            add(f0 + 8 + i, val=fz, m=fz > 0)
        se = S.season.to_numpy()
        for s, i in seas.items():
            if i:
                add(f0 + 10 + i, m=se == s)
        X = sparse.csr_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(n, f0 + k))
        h = (dur if exposure is None else exposure(att)) / 3600
        keep = h > 0
        Xs.append(X[keep]); hs.append(h[keep]); ys.append(count(att)[keep])
    return Xs, hs, ys


def normal(Xs, hs, ys, part, n_part):
    """Normal equations split by `part` (a game-level label per stint row)."""
    G, b = [], []
    for q in range(n_part):
        g, bb = 0, 0
        for X, h, y, p in zip(Xs, hs, ys, part):
            m = p == q
            Xm = X[m]
            g = g + (Xm.T @ Xm.multiply(h[m][:, None]).tocsr()).toarray()
            bb = bb + Xm.T @ y[m]
        G.append(g); b.append(bb)
    return G, b


def solve(G, b, ns, ng, lam_s, lam_g):
    d = np.zeros(len(b))
    d[:2 * ns], d[2 * ns:2 * ns + ng] = lam_s, lam_g
    A = G.copy()
    A[np.diag_indices_from(A)] += d
    use = np.diag(A) > 0                       # empty fixed effects drop out
    out = np.zeros(len(b))
    out[use] = cho_solve(cho_factor(A[np.ix_(use, use)], lower=True, overwrite_a=True), b[use])
    return out


def held_out(G, b, beta):
    return float(beta @ G @ beta - 2 * beta @ b)


def cv(Gf, bf, ns, ng, grid_s=GRID, grid_g=GRID, goalies=True):
    """Coordinate search over (skater, goalie) penalties. Returns best and table."""
    GT, bT = sum(Gf), sum(bf)
    seen = {}

    def err(ls, lg):
        if (ls, lg) not in seen:
            seen[(ls, lg)] = sum(held_out(g, b, solve(GT - g, bT - b, ns, ng, ls, lg)) for g, b in zip(Gf, bf))
        return seen[(ls, lg)]
    ls, lg = 100., 100.
    for _ in range(3):
        old = (ls, lg)
        ls = min(grid_s, key=lambda v: err(v, lg))
        if goalies:
            lg = min(grid_g, key=lambda v: err(ls, v))
        if (ls, lg) == old:
            break
    return ls, lg, seen[(ls, lg)], seen


def labels(S, kind, hs_mask, seed=9):
    g = S.game.to_numpy()
    if kind == "half":
        lab = g % 2
    else:
        u, inv = np.unique(g, return_inverse=True)
        lab = (np.random.default_rng(seed).permutation(len(u)) % 5)[inv]
    return [lab[m] for m in hs_mask]


def minutes(S, col="dur"):
    """Seconds of `col` per skater. col may be a dict {'h':..., 'a':...}."""
    out = {}
    for c in "ha":
        w = S[col].to_numpy(float) if isinstance(col, str) else col[c]
        for j in range(5):
            s = pd.Series(w).groupby(S[f"{c}{j}"].to_numpy()).sum()
            for k, v in s.items():
                out[k] = out.get(k, 0.) + v
    return pd.Series(out, dtype=float)


def r(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def positions():
    b = pd.read_parquet("/Users/brendanwaterval/Projects/goat-hockey/hockey_mart/data/mart/box_player_game.parquet",
                        columns=["nhl_pid", "name", "pos", "game_id", "season"])
    b = b[(b.game_id // 10000 % 100) == 2]
    g = b.groupby("nhl_pid")
    return pd.DataFrame({"pos": g.pos.agg(lambda s: s.mode().iloc[0] if s.notna().any() else None),
                         "name": g.name.last(), "gp": g.game_id.nunique()})
