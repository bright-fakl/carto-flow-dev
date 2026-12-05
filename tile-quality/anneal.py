"""Prototype: simulated annealing on the energy of the one-tile-per-region program.

Same terms as ``_single._Problem`` (position and land, lost borders, false contacts, coasts, split land
masses) plus an optional term for empty land tiles that are enclosed.
"""

from __future__ import annotations

import numpy as np
from numba import njit
from scipy.optimize import linear_sum_assignment

import carto_flow.symbol_cartogram.layouts.tiles._single as S


def arrays(p: S._Problem, polygons, working, hole=0.0, hole2=0.0):
    """Dense arrays of one problem."""
    import math

    import shapely

    n, m = p.n, len(p.centers)
    degree = max(len(x) for x in p.nbrs)
    nbr = np.full((m, degree), -1, np.int64)
    for t, x in enumerate(p.nbrs):
        nbr[t, : len(x)] = x
    border = np.zeros((n, n))
    for (a, b), share in zip(p.pairs, p.share, strict=True):
        w = S._BRIDGE if (a, b) in p.bridges else S._BORDER * (1.0 + 3.0 * min(share / S._FULL_SHARE, 1.0))
        border[a, b] = border[b, a] = w
    contact = np.array([[0.0 if a == b or p.neighbor[a, b] else p.contact_weight(a, b) for b in range(n)] for a in range(n)])
    width = max(1, int(p.neighbor.sum(1).max()))
    friends = np.full((n, width), -1, np.int64)
    for a in range(n):
        x = np.flatnonzero(p.neighbor[a])
        friends[a, : len(x)] = x
    side = np.full((n, m), -1, np.int64)
    coast = np.zeros(n)
    aligned = math.cos(math.radians(180.0 / degree + 5.0))
    centers = np.asarray(p.centers, float)
    for r in np.flatnonzero(p.coast_share >= S._COAST_SHARE):
        coast[r] = S._COAST * p.coast_share[r]
        for t in range(m):
            around = np.asarray(p.nbrs[t])
            offset = centers[around] - centers[t]
            cosine = offset @ p.coast_direction[r] / np.linalg.norm(offset, axis=1)
            k = int(np.argmax(cosine))
            if cosine[k] >= aligned:
                side[r, t] = around[k]
    land = shapely.union_all(list(working))
    shapely.prepare(land)
    tiles = np.asarray(polygons, dtype=object)
    cover = np.minimum(shapely.area(shapely.intersection(tiles, land)) / shapely.area(tiles), 1.0)
    full = np.array([len(x) == degree for x in p.nbrs])
    penalty = np.zeros((m, degree + 1))
    penalty[full, degree] = hole * cover[full]
    penalty[full, degree - 1] = hole2 * cover[full]
    return dict(
        cost=np.ascontiguousarray(p.cost), nbr=nbr, centers=centers, position=p.position, border=border,
        contact=contact, friends=friends, side=side, coast=coast, penalty=penalty, part=np.asarray(p.part, np.int64),
    )


@njit(cache=False)
def lost(a, b, T, nbr, centers, position):
    ta, tb = T[a], T[b]
    for k in range(nbr.shape[1]):
        if nbr[ta, k] == tb:
            dot = (centers[tb, 0] - centers[ta, 0]) * (position[b, 0] - position[a, 0]) + (
                centers[tb, 1] - centers[ta, 1]
            ) * (position[b, 1] - position[a, 1])
            return not dot > 0
    return True


@njit(cache=False)
def local(movers, nm, others, no, empties, ne, T, occ, cost, nbr, centers, position, border, contact, friends, side,
          coast, penalty, is_mover):
    """Energy of every term that the tiles of a move can change."""
    e = 0.0
    for i in range(nm):
        a = movers[i]
        ta = T[a]
        e += cost[a, ta]
        for k in range(friends.shape[1]):
            b = friends[a, k]
            if b < 0:
                break
            if is_mover[b] and b < a:
                continue
            if lost(a, b, T, nbr, centers, position):
                e += border[a, b]
        for k in range(nbr.shape[1]):
            v = nbr[ta, k]
            if v < 0:
                break
            b = occ[v]
            if b >= 0 and not (is_mover[b] and b < a):
                e += contact[a, b]
        s = side[a, ta]
        if s >= 0 and occ[s] >= 0:
            e += coast[a]
    for i in range(no):
        q = others[i]
        s = side[q, T[q]]
        if s >= 0 and occ[s] >= 0:
            e += coast[q]
    for i in range(ne):
        u = empties[i]
        if occ[u] < 0:
            count = 0
            for k in range(nbr.shape[1]):
                v = nbr[u, k]
                if v >= 0 and occ[v] >= 0:
                    count += 1
            e += penalty[u, count]
    return e


@njit(cache=False)
def pieces(land, T, occ, nbr, part, members, start, seen, stack, stamp):
    """Number of connected pieces of a land mass."""
    count = 0
    for i in range(start[land], start[land + 1]):
        r = members[i]
        if seen[r] == stamp:
            continue
        count += 1
        seen[r] = stamp
        stack[0] = r
        top = 1
        while top:
            top -= 1
            t = T[stack[top]]
            for k in range(nbr.shape[1]):
                v = nbr[t, k]
                if v < 0:
                    break
                b = occ[v]
                if b >= 0 and part[b] == land and seen[b] != stamp:
                    seen[b] = stamp
                    stack[top] = b
                    top += 1
    return count


@njit(cache=False)
def anneal(T, reach, cost, nbr, centers, position, border, contact, friends, side, coast, penalty, part, members, start,
           n_moves, t_high, t_low, cut, seed, max_chain):
    np.random.seed(seed)
    n, m = cost.shape
    degree = nbr.shape[1]
    occ = np.full(m, -1)
    for r in range(n):
        occ[T[r]] = r
    n_land = len(start) - 1
    seen = np.zeros(n, np.int64)
    stack = np.zeros(n, np.int64)
    stamp = 0
    count = np.zeros(n_land, np.int64)
    stray = 0
    for j in range(n_land):
        stamp += 1
        count[j] = pieces(j, T, occ, nbr, part, members, start, seen, stack, stamp)
        stray += count[j] - 1
    size = max_chain + 1
    movers = np.zeros(size, np.int64)
    old = np.zeros(size, np.int64)
    new = np.zeros(size, np.int64)
    changed = np.zeros(2 * size, np.int64)
    others = np.zeros(2 * size * degree, np.int64)
    empties = np.zeros(2 * size * (degree + 1), np.int64)
    is_mover = np.zeros(n, np.bool_)
    other_mark = np.zeros(n, np.int64)
    tile_mark = np.zeros(m, np.int64)
    lands = np.zeros(size, np.int64)
    new_count = np.zeros(size, np.int64)
    energy = 0.0
    best = 0.0
    best_T = T.copy()
    ratio = t_low / t_high
    mark = 0
    for step in range(n_moves):
        temperature = t_high * ratio ** (step / n_moves)
        r = np.random.randint(n)
        here = T[r]
        u = np.random.random()
        target = -1
        if u < 0.5:
            target = nbr[here, np.random.randint(degree)]
        elif u < 0.85:
            nf = 0
            while nf < friends.shape[1] and friends[r, nf] >= 0:
                nf += 1
            if nf:
                target = nbr[T[friends[r, np.random.randint(nf)]], np.random.randint(degree)]
        else:
            target = nbr[here, np.random.randint(degree)]
            if target >= 0:
                target = nbr[target, np.random.randint(degree)]
        if target < 0 or target == here or not reach[r, target]:
            continue
        # moves: r to target; an occupant swaps back or pushes on along a chain
        movers[0], old[0], new[0] = r, here, target
        nm = 1
        valid = True
        s = occ[target]
        if s >= 0:
            if np.random.random() < 0.5:
                movers[1], old[1], new[1] = s, target, here
                valid = reach[s, here]
                nm = 2
            else:
                at = target
                while True:
                    if nm >= max_chain:
                        valid = False
                        break
                    nxt = nbr[at, np.random.randint(degree)]
                    if nxt < 0 or not reach[s, nxt]:
                        valid = False
                        break
                    taken = False
                    for i in range(nm):
                        if new[i] == nxt:
                            taken = True
                    if taken:
                        valid = False
                        break
                    movers[nm], old[nm], new[nm] = s, at, nxt
                    nm += 1
                    q = occ[nxt]
                    if q < 0 or q == r:
                        break
                    s = q
                    at = nxt
        if not valid:
            continue
        mark += 1
        nc = 0
        for i in range(nm):
            is_mover[movers[i]] = True
            for t in (old[i], new[i]):
                if tile_mark[t] != -mark:
                    tile_mark[t] = -mark
                    changed[nc] = t
                    nc += 1
        no = 0
        ne = 0
        for i in range(nc):
            t = changed[i]
            if tile_mark[t] != mark:
                tile_mark[t] = mark
                empties[ne] = t
                ne += 1
            for k in range(degree):
                v = nbr[t, k]
                if v < 0:
                    break
                if tile_mark[v] != mark:
                    tile_mark[v] = mark
                    empties[ne] = v
                    ne += 1
                q = occ[v]
                if q >= 0 and not is_mover[q] and other_mark[q] != mark:
                    other_mark[q] = mark
                    others[no] = q
                    no += 1
        before = local(movers, nm, others, no, empties, ne, T, occ, cost, nbr, centers, position, border, contact,
                       friends, side, coast, penalty, is_mover)
        for i in range(nm):
            occ[old[i]] = -1
        for i in range(nm):
            T[movers[i]] = new[i]
            occ[new[i]] = movers[i]
        delta = local(movers, nm, others, no, empties, ne, T, occ, cost, nbr, centers, position, border, contact,
                      friends, side, coast, penalty, is_mover) - before
        threshold = -temperature * np.log(1.0 - np.random.random())
        accept = delta - cut * stray <= threshold
        nl = 0
        change = 0
        if accept:
            for i in range(nm):
                j = part[movers[i]]
                known = False
                for k in range(nl):
                    if lands[k] == j:
                        known = True
                if not known:
                    lands[nl] = j
                    stamp += 1
                    new_count[nl] = pieces(j, T, occ, nbr, part, members, start, seen, stack, stamp)
                    change += new_count[nl] - count[j]
                    nl += 1
            delta += cut * change
            accept = delta <= threshold
        if accept:
            stray += change
            for k in range(nl):
                count[lands[k]] = new_count[k]
            energy += delta
            if energy < best - 1e-9:
                best = energy
                best_T[:] = T
        else:
            for i in range(nm):
                occ[new[i]] = -1
            for i in range(nm):
                T[movers[i]] = old[i]
                occ[old[i]] = movers[i]
        for i in range(nm):
            is_mover[movers[i]] = False
    return best_T


def energy(T, a, cut):
    """Full energy, computed independently of the moves."""
    n, m = a["cost"].shape
    nbr, centers, position = a["nbr"], a["centers"], a["position"]
    occ = np.full(m, -1)
    occ[T] = np.arange(n)
    adj = np.zeros((n, n), bool)
    e = a["cost"][np.arange(n), T].sum()
    for r in range(n):
        for v in nbr[T[r]]:
            if v >= 0 and occ[v] >= 0:
                adj[r, occ[v]] = True
    d = centers[T][None, :, :] - centers[T][:, None, :]
    t = position[None, :, :] - position[:, None, :]
    kept = adj & ((d * t).sum(-1) > 0)
    e += np.triu(a["border"] * ~kept, 1).sum() + np.triu(a["contact"] * adj, 1).sum()
    for r in range(n):
        s = a["side"][r, T[r]]
        if s >= 0 and occ[s] >= 0:
            e += a["coast"][r]
    for u in range(m):
        if occ[u] < 0:
            e += a["penalty"][u, sum(1 for v in nbr[u] if v >= 0 and occ[v] >= 0)]
    from scipy.sparse import csr_array
    from scipy.sparse.csgraph import connected_components

    for j in range(a["part"].max() + 1):
        x = np.flatnonzero(a["part"] == j)
        e += cut * (connected_components(csr_array(adj[np.ix_(x, x)]), directed=False)[0] - 1)
    return float(e)


def solve(a, nbr_lists, sweeps=20000, t_high=3.0, t_low=0.05, hops=3, cut=S._CUT, seed=0, max_chain=5, start=None, anchor=None):
    n, m = a["cost"].shape
    if start is None:
        rows, cols = linear_sum_assignment(a["cost"])
        start = np.empty(n, np.int64)
        start[rows] = cols
    reach = np.zeros((n, m), bool)
    for r in range(n):
        front = {int((start if anchor is None else anchor)[r])}
        seen = set(front)
        for _ in range(hops):
            front = {u for t in front for u in nbr_lists[t]} - seen
            seen |= front
        reach[r, list(seen)] = True
    order = np.argsort(a["part"], kind="stable")
    first = np.r_[0, np.cumsum(np.bincount(a["part"]))]
    return anneal(
        np.array(start, np.int64), reach, a["cost"], a["nbr"], a["centers"], a["position"], a["border"], a["contact"],
        a["friends"], a["side"], a["coast"], a["penalty"], a["part"], order.astype(np.int64), first.astype(np.int64),
        int(sweeps * n), t_high, t_low, cut, seed, max_chain,
    )


def search(a, nbr_lists, restarts=1, reheat=1, seed=0, **kw):
    """Best of independent runs (restarts), or runs that each continue from the best result so far (reheat)."""
    best, found, start = np.inf, None, None
    rows, cols = linear_sum_assignment(a["cost"])
    first = np.empty(a["cost"].shape[0], np.int64)
    first[rows] = cols
    for k in range(restarts * reheat):
        T = solve(a, nbr_lists, seed=1000 * seed + k, start=first if start is None or reheat == 1 else start,
                  anchor=first, **kw)
        e = energy_fast(T, a, kw.get("cut", S._CUT))
        if e < best:
            best, found = e, T
        start = found
    return found


def energy_fast(T, a, cut):
    return energy(T, a, cut)
