"""Prototype ZC2 of the follow-up study: zengine2.py (ZC) with border cost 2 - stickiness, plus options.

Options added to zengine2.compact_z:

- ``exposure`` (e, default 0): the tension of a coast edge of region i is 1 - mu_i with mu_i = e * f_i, f_i the share
  of the region's input perimeter that is coast. Regions with a long input coast pay less for coast, so they keep it.
- ``snapshots``: a list that receives (t, geometries, stats so far) after every continuation step.
- Speed-ups: ``early_solve`` (solver keyword arguments for the continuation steps before the last, for example a looser
  energy tolerance), ``cache_order`` (reuse the fill-reducing ordering of the saddle-point matrix across problems
  whose unknowns are the same), ``steps``.
- ``coast_floor`` (q, default 0): region i keeps a coast of at least q * f_i * 2 sqrt(pi T_i), the share f_i of the
  perimeter of a disk of its target area T_i. Its coast arcs get the barrier that protected borders have, with the
  floor split over its arcs in proportion to their lengths at the start of each round (and at most 0.9 of the length
  an arc has then, so that the start is admissible).

The rest of this docstring is that of zengine2.py.

Prototype ZC: prototype Z with continuation (quasi-static path from the input to the requested parameters).

With steps = m, the run solves for t = 1/m, 2/m, ..., 1 in turn, at strength t * s and stickiness 1 - t (1 - k),
each to the end of its topology changes, starting from the result of the previous t. Otherwise as prototype Z:

Prototype Z: continuous release in the existing mesh engine.

Differences from the library engine (``carto_flow.compaction.engine``):

- One cut parameter ``release`` (r). A releasable border is released when its length at the end of a converged
  descent is below l_r = r * sqrt(smaller target area). A thin arm is zipped when its two walls are closer than
  w_c = width_factor * r * sqrt(target area). Both are decided on the converged state, never on a transient.
- The descent is never stopped early by a short border: releasable borders get the same barrier as protected ones,
  active below l_r with a hard floor at l_r / 2, so a border that tension drives to zero waits at the threshold.
- No thin-arm chord test, no retraction budget. A zip removes only the stretch of an arm that is already narrower than
  w_c (walk capped at ``walk_rel`` * sqrt(area) per round), so the geometry changes by at most about w_c.
- Deterministic order: releases by length / threshold, zips by ring and position. All non-overlapping operations
  of a round are applied; then a new descent.
- Kept: exchange (T1) of the library, retract (with the water-on-both-sides case allowed for zero-width arms), the
  guard against undoing an exchange, protection after a failed exchange, validity checks, islands.

Options for variants: ``scale_cost`` (l_r times sqrt(border cost)), ``max_rounds`` (1 = single topology pass),
``zip_arms`` (False = releases only), ``remesh`` (resample arcs to the spacing after each topology change).
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import shapely

import carto_flow.compaction.engine as E
import carto_flow.compaction.problem as PR
from carto_flow.compaction import _kernels as K
from carto_flow.compaction.islands import assemble
from carto_flow.compaction.mesh import WATER, build_mesh, mesh_from_rings, signed_area
from carto_flow.compaction.problem import Problem, border_cost
from carto_flow.compaction.solver import solve as _solve
from carto_flow.compaction.surgery import _after_run, exchange, rings_valid

PR.MAX_BORDER_COST = 2.0  # ZC2: border cost 2 - stickiness

RELEASE_SLACK = 1.1  # a border waiting in the barrier zone (below l_r) stops slightly above it

ORDER_CACHE: dict = {}  # (free, act) bytes -> (free, act, q, qinv), used with cache_order


def coast_share(geometries):
    """Share of every region's input perimeter that is coast (borders no other region)."""
    g = np.asarray(geometries, dtype=object)
    u = shapely.union_all(g).boundary
    return np.array([shapely.length(shapely.intersection(x.boundary, u)) for x in g]) / shapely.length(g)


class ZProblem(Problem):
    def __init__(self, *a, release=0.05, scale_cost=False, stickiness=1.0, mu=None, floor=None, **kw):
        rel = release * (np.sqrt(border_cost(stickiness)) if scale_cost else 1.0)
        super().__init__(*a, release_rel=rel, **kw)
        self.can_release = self.releasable.copy()
        # releasable borders: barrier below l_r, floor at l_r / 2; never end the descent early
        self.arc_min = np.where(self.can_release, 0.5 * self.release_length, self.arc_min)
        self.releasable = np.zeros_like(self.can_release)
        if mu is not None:  # exposure: coast edges of region i weigh 1 - mu_i
            region = self.mesh.part_region[self.ep]
            self.tension = np.where(self.shared, self.tension, 1.0 - mu[region])
        if floor is not None:  # coast floor: region r keeps coast of at least floor[r] (barrier on its coast arcs)
            pr = self.mesh.part_region
            coast_arcs = [(i, pr[[p for p in sd if p != WATER][0]]) for i, sd in enumerate(self.sides)
                          if WATER in sd and len(set(sd)) == 2 and self.mesh.arcs[i][0] != self.mesh.arcs[i][-1]]
            total = np.zeros(self.mesh.n_regions)
            for i, r in coast_arcs:
                total[r] += self.L0[i]
            for i, r in coast_arcs:
                want = 0.5 * floor[r] * self.L0[i] / total[r]  # the barrier starts at twice arc_min
                self.arc_min[i] = max(self.arc_min[i], min(want, 0.45 * self.L0[i]))


def retract_any(rings, positions, anchors, problem, X, ring_index, tip, forward, backward):
    """surgery.retract, but a zero-width arm with water on both sides may be cut too (its area is negligible)."""
    ring = rings[ring_index][2]
    owner = problem.owner
    ahead = owner.get((forward[1], forward[0]), WATER)
    behind = owner.get((backward[0], backward[1]), WATER)
    start, end = backward[-1], forward[-1]
    stretch = list(backward[::-1]) + list(forward[1:])
    rest = _after_run(list(ring), stretch)
    if rest is None:
        return None
    new_junction = None if ahead == behind else len(positions)
    own = [start, end, *rest] if new_junction is None else [start, new_junction, end, *rest]
    out = []
    for k, (region, p, other) in enumerate(rings):
        other = list(other)
        if k == ring_index:
            other = own
        elif ahead == behind and p == ahead and ahead != WATER:
            tail = _after_run(other, stretch[::-1])
            if tail is None:
                return None
            other = [end, start, *tail]
        elif ahead != behind and p == ahead:
            tail = _after_run(other, list(forward[::-1]))
            if tail is None:
                return None
            other = [end, new_junction, tip, *tail]
        elif ahead != behind and p == behind:
            tail = _after_run(other, list(backward))
            if tail is None:
                return None
            other = [tip, new_junction, start, *tail]
        out.append((region, p, other))
    rings[:] = out
    if new_junction is not None:
        middle = 0.5 * (X[start] + X[end])
        positions.append(middle)
        anchors.append(middle)
        anchors[tip] = np.asarray(X[tip]).copy()
    return set(stretch)


def find_thin_arms(problem, X, wc_rel, walk_rel=0.25, sep_h=1.0):
    """Arms whose two walls are closer than w_c = wc_rel * sqrt(target area).

    For every vertex of an exterior ring: the distance to the nearest edge of the same ring that is at least
    max(4 d, sep_h * h) away along the ring and lies across the part (the midpoint is inside it). Vertices with distance
    below w_c are pinched. A run of pinched vertices that passes through a tip (both walls belong to one run) is an
    arm; the tip is the middle of the run, and the walks go from the tip to the ends of the run, stopping at a junction
    and capped at walk_rel * sqrt(area). Returns (ring index, tip, forward, backward, width at the base).
    """
    mesh = problem.mesh
    h = problem.h
    degree = {v: len(p) for v, p in problem.phases.items()}
    out = []
    for ri, (region, part, ids) in enumerate(mesh.rings):
        P = X[ids]
        if signed_area(P) <= 0 or len(ids) < 8:
            continue
        n = len(ids)
        wc = wc_rel * np.sqrt(problem.Tr[region])
        seg = np.linalg.norm(np.roll(P, -1, axis=0) - P, axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        per = s[-1]
        lines = shapely.linestrings(np.stack([P, np.roll(P, -1, axis=0)], axis=1))
        tree = shapely.STRtree(lines)
        pts = shapely.points(P)
        qi, qe = tree.query(pts, predicate="dwithin", distance=wc)
        if len(qi) == 0:
            continue
        d = shapely.distance(pts[qi], lines[qe])
        se = s[qe] + 0.5 * seg[qe]
        sep = np.abs(((s[qi] - se + per / 2) % per) - per / 2)
        ok = sep > np.maximum(4 * d, sep_h * h)
        qi, qe, d = qi[ok], qe[ok], d[ok]
        if len(qi) == 0:
            continue
        # across the part: the midpoint between the vertex and the nearest point of the edge is inside the part
        near = shapely.get_coordinates(shapely.shortest_line(pts[qi], lines[qe]))[1::2]
        mid = 0.5 * (P[qi] + near)
        poly = shapely.Polygon(P)
        inside = shapely.contains_xy(poly, mid[:, 0], mid[:, 1]) | (d < 1e-3 * h)
        pinched = np.zeros(n, bool)
        pinched[qi[inside]] = True
        if not pinched.any() or pinched.all():
            continue
        # runs of pinched vertices (circular), bridging gaps shorter than sep_h * h + 4 wc along the ring
        idx = np.where(pinched)[0]
        start0 = idx[np.argmax(np.diff(np.concatenate([idx, [idx[0] + n]])))] + 1  # first index after the largest gap
        order = [(start0 + k) % n for k in range(n)]
        runs, cur, last_s = [], [], None
        for k in order:
            if not pinched[k]:
                continue
            if cur and ((s[k] - last_s) % per) > sep_h * h + 4 * wc:
                runs.append(cur)
                cur = []
            cur.append(k)
            last_s = s[k]
        if cur:
            runs.append(cur)
        for run in runs:
            a, b = run[0], run[-1]
            length = (s[b] - s[a]) % per
            if length < 2 * sep_h * h:
                continue
            # an arm: the two ends of the run face each other (the run folds back)
            ends_close = np.linalg.norm(P[a] - P[b]) < 2 * wc + 0.5 * h
            if not ends_close:
                continue
            # tip: the vertex of the run farthest from the base (the midpoint of its two ends)
            base = 0.5 * (P[a] + P[b])
            ks = [(a + t) % n for t in range(((b - a) % n) + 1)]
            tip_k = max(ks, key=lambda k: np.linalg.norm(P[k] - base))
            junction = [k for k in ks if degree.get(int(ids[k]), 2) >= 3]
            if junction:  # a junction inside the run: the tip moves to the junction nearest the far end
                tip_k = max(junction, key=lambda k: np.linalg.norm(P[k] - base))
            if degree.get(int(ids[tip_k]), 2) > 3:
                continue
            cap = walk_rel * np.sqrt(problem.Tr[region])
            walks = []
            for direction, endk in ((1, b), (-1, a)):
                walk = [int(ids[tip_k])]
                k = tip_k
                travelled = 0.0
                while k != endk:
                    k2 = (k + direction) % n
                    travelled += np.linalg.norm(P[k2] - P[k])
                    if degree.get(int(ids[k2]), 2) >= 3 or travelled > cap:
                        break
                    walk.append(int(ids[k2]))
                    k = k2
                walks.append(walk)
            fw, bw = walks
            # equal reach on both walls: trim the longer walk to the arclength of the shorter one
            la = [np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X[w], axis=0), axis=1))]) for w in walks]
            reach = min(la[0][-1], la[1][-1])
            fw = fw[: max(2, int(np.searchsorted(la[0], reach * 1.0001)) )]
            bw = bw[: max(2, int(np.searchsorted(la[1], reach * 1.0001)) )]
            if len(fw) > 1 and len(bw) > 1:
                out.append((ri, int(ids[tip_k]), fw, bw, float(np.linalg.norm(P[a] - P[b]))))
    return out


def _resample(mesh, X, anchor, coast):
    """Resample every arc to about the mesh spacing (junctions kept); anchors and coast marks are interpolated."""
    h = mesh.spacing
    arcs = mesh.arcs
    key = {}
    for i, ids in enumerate(arcs):
        key[(int(ids[0]), int(ids[1]))] = (i, 1)
        key[(int(ids[-1]), int(ids[-2]))] = (i, -1)
    newX, newA, newC = list(X), list(anchor), list(coast)
    arc_new = []
    for ids in arcs:
        P = X[ids]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        closed = ids[0] == ids[-1]
        m = max(int(np.ceil(s[-1] / h)), 3 if closed else 2)
        t = np.linspace(0, s[-1], m + 1)[1:-1]
        Q = np.column_stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])
        A = anchor[ids]
        QA = np.column_stack([np.interp(t, s, A[:, 0]), np.interp(t, s, A[:, 1])])
        cst = bool(coast[ids[1:-1]].any()) if len(ids) > 2 else bool(coast[ids[0]] and coast[ids[-1]])
        new_ids = list(range(len(newX), len(newX) + len(Q)))
        newX.extend(Q)
        newA.extend(QA)
        newC.extend([cst] * len(Q))
        arc_new.append([int(ids[0]), *new_ids, int(ids[-1])])
    loop_of = {int(v): i for i, ids in enumerate(arcs) if ids[0] == ids[-1] for v in ids}
    junction = set()
    for ids in arcs:
        if ids[0] != ids[-1]:
            junction.update((int(ids[0]), int(ids[-1])))
    rings = []
    for r, p, ids in mesh.rings:
        ids = [int(v) for v in ids]
        js = [k for k, v in enumerate(ids) if v in junction]
        if not js:  # a closed loop arc
            i = loop_of.get(ids[0])
            if i is None:
                rings.append((r, p, np.array(ids)))
                continue
            a_ids = [int(v) for v in arcs[i][:-1]]
            j0 = a_ids.index(ids[0])
            forward = a_ids[(j0 + 1) % len(a_ids)] == ids[1]
            seq = arc_new[i][:-1] if forward else arc_new[i][::-1][:-1]
            rings.append((r, p, np.array(seq)))
            continue
        ids = ids[js[0]:] + ids[: js[0]]
        out = []
        k = 0
        n = len(ids)
        while k < n:
            a, b = ids[k], ids[(k + 1) % n]
            i, dr = key[(a, b)]
            seq = arc_new[i] if dr == 1 else arc_new[i][::-1]
            out.extend(seq[:-1])
            k += len(arcs[i]) - 1
        rings.append((r, p, np.array(out)))
    newX = np.asarray(newX)
    newA = np.asarray(newA)
    newC = np.asarray(newC)
    m2, used = mesh_from_rings(newX, rings, mesh.n_regions, mesh.spacing, mesh.islands)
    return m2, newA[used], newC[used]


def compact_z(
    geometries, targets, strength, coast_weight, stickiness, release=0.05, width_factor=0.5, max_rounds=60,
    zip_arms=True, scale_cost=False, remesh=True, max_iterations=2000, walk_rel=0.25, log=None, steps=5,
    exposure=0.0, snapshots=None, early_solve=None, cache_order=False, last_solve=None, coast_floor=0.0,
):
    original = list(geometries)
    first = build_mesh(original)
    mesh, anchor, coast = first, first.X.copy(), first.outline.copy()
    outline = E._outline_segments(first)
    protected: set = set()
    history: set = set()
    stats = defaultdict(int)
    mu = exposure * coast_share(original) if exposure else None
    # coast floor q: region i keeps a coast of at least q * f_i * (perimeter of a disk of its target area)
    floor = coast_floor * coast_share(original) * 2 * np.sqrt(np.pi * np.asarray(targets)) if coast_floor else None

    par = {}
    prev = {}

    def problem_for(mesh, anchor, coast):
        p = ZProblem(mesh, targets, anchor, coast, outline, par["s"], coast_weight, par["k"], False, protected,
                     release=release, scale_cost=scale_cost, stickiness=par["k"], mu=mu, floor=floor)
        if cache_order and prev.get("mesh") is mesh:  # same mesh: the same unknowns unless pins changed
            p._order = prev["problem"]._order
        prev["mesh"], prev["problem"] = mesh, p
        return p

    def solve(problem, max_iterations):
        kw = dict(max_iterations=max_iterations)
        kw.update((early_solve if (early_solve and par["t"] < 1) else last_solve) or {})
        return _solve(problem, **kw)

    total_rounds = 0
    for t in np.arange(1, steps + 1) / steps:
      par["t"] = t
      par["s"], par["k"] = strength * t, 1 - (1 - stickiness) * t
      rounds = 0
      finished = False
      stats["idle"] = 0
      X = mesh.X
      while rounds < max_rounds:
        rounds += 1
        problem = problem_for(mesh, anchor, coast)
        L = problem.arc_lengths(mesh.X)
        pre = np.where(problem.can_release & (L < problem.release_length))[0]
        if len(pre):  # borders already below the threshold: release without a descent
            X = mesh.X
            releases = sorted(pre, key=lambda a: L[a] / problem.release_length[a])
            arms = []
        else:
            sol = solve(problem, max_iterations)
            stats["iterations"] += sol.iterations
            X = sol.X
            L = problem.arc_lengths(X)
            rel = np.where(problem.can_release & (L < RELEASE_SLACK * problem.release_length))[0]
            releases = sorted(rel, key=lambda a: L[a] / problem.release_length[a])
            arms = find_thin_arms(problem, X, width_factor * release, walk_rel) if zip_arms else []
        if not releases and not arms:
            finished = True
            mesh.X = X
            break
        rings = [(r, p, [int(v) for v in ids]) for r, p, ids in mesh.rings]
        positions, anchors = list(X), list(anchor)
        touched: set = set()
        applied = 0
        region = mesh.part_region
        for a in releases:
            a = int(a)
            if problem.kind[a] is None or touched.intersection(int(v) for v in mesh.arcs[a]):
                continue
            left, right, k, m = problem.kind[a]
            parted = frozenset((int(region[left]), int(region[right])))
            joined = frozenset(int(region[x]) if x != WATER else WATER for x in (k, m))
            if (joined, parted) in history:
                protected.add(problem.arc_key(a))
                stats["undo_refused"] += 1
                continue
            parts = {x for x in problem.kind[a] if x != WATER}
            offset = 0.75 * problem.release_length[a]  # the new border is 1.5 times the threshold
            changed = None
            for _ in range(4):
                trial = list(rings), list(positions), list(anchors)
                changed = exchange(*trial, problem, X, a, offset)
                if changed is not None and rings_valid(trial[0], np.asarray(trial[1]), parts):
                    break
                changed = None
                offset *= 0.6
            if changed is None:
                protected.add(problem.arc_key(a))
                stats["exchange_failed"] += 1
                continue
            history.add((parted, joined))
            rings, positions, anchors = trial
            touched |= changed
            applied += 1
            stats["releases"] += 1
            if log is not None:
                log.append((rounds, "release", tuple(sorted(parted)), tuple(sorted(joined, key=str))))
        for ri, tip, fw, bw, width in arms:
            if touched.intersection(fw) or touched.intersection(bw):
                continue
            part = mesh.rings[ri][1]
            owner = problem.owner
            sides = {owner.get((fw[1], fw[0]), WATER), owner.get((bw[0], bw[1]), WATER)}
            parts = {part} | {p for p in sides if p != WATER}
            nf, nb = len(fw), len(bw)
            changed = None
            while changed is None and min(nf, nb) >= 2:
                trial = list(rings), list(positions), list(anchors)
                changed = retract_any(*trial, problem, X, ri, tip, fw[:nf], bw[:nb])
                if changed is not None and not rings_valid(trial[0], np.asarray(trial[1]), parts):
                    changed = None
                nf = (nf + 1) // 2 if nf > 2 else 1
                nb = (nb + 1) // 2 if nb > 2 else 1
            if changed is None:
                stats["zip_failed"] += 1
                continue
            rings, positions, anchors = trial
            touched |= changed
            applied += 1
            stats["zips"] += 1
            if log is not None:
                log.append((rounds, "zip", int(mesh.part_region[part]), width))
        if not applied:
            mesh.X = X
            # nothing could be applied: the pending operations are now protected or failed; one more round decides
            stats["idle"] += 1
            if stats["idle"] >= 2:
                finished = True
                break
            continue
        rings = [(r, p, np.array(ids)) for r, p, ids in rings]
        mesh, used = mesh_from_rings(np.asarray(positions), rings, mesh.n_regions, mesh.spacing, first.islands)
        anchor = np.asarray(anchors)[used]
        coast = np.concatenate([coast, np.zeros(len(positions) - len(coast), bool)])[used]
        if remesh:
            mesh, anchor, coast = _resample(mesh, mesh.X, anchor, coast)
      if not finished:  # the round limit ended the run right after a topology change: relax once more
          problem = problem_for(mesh, anchor, coast)
          sol = solve(problem, max_iterations)
          stats["iterations"] += sol.iterations
          mesh.X = sol.X
      total_rounds += rounds
      if snapshots is not None:
          snapshots.append((float(t), assemble(mesh, mesh.X, anchor, original), dict(stats)))
      if log is not None:
          log.append((float(t), "step end", rounds, stats["iterations"]))
    stats["rounds"] = total_rounds
    stats["finished"] = int(finished)
    return assemble(mesh, mesh.X, anchor, original), dict(stats)


def run_z(case, stickiness=1.0, strength=0.3, coast_weight=30.0, release=0.05, **kw):
    import time

    import lib2

    g = lib2.data()[case]
    geoms = list(shapely.force_2d(np.asarray(g.geometry.values, dtype=object)))
    targets = shapely.area(np.asarray(geoms, dtype=object))
    t0 = time.perf_counter()
    out, stats = compact_z(geoms, targets, strength, coast_weight, stickiness, release=release, **kw)
    return np.asarray(out, dtype=object), time.perf_counter() - t0, stats
