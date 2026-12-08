"""Shared harness of the compaction studies (copied from the second study; the library is vendored at 59e4236): data, runs of the current algorithm, metrics, drawing."""

import os
import pickle
import sys
import time
import warnings

H = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(H)
sys.path.insert(0, H + "/vendor/src")
warnings.filterwarnings("ignore")

import numpy as np  # noqa: E402
import shapely  # noqa: E402

D = None


def data():
    """{'sa': equal-area South America, 'us': US states, 'eu': Europe without Russia, ...} (from the first study)."""
    global D
    if D is None:
        D = pickle.load(open(H + "/data/data.pkl", "rb"))
        if "af" not in D and os.path.exists(H + "/data/africa.pkl"):
            D["af"] = pickle.load(open(H + "/data/africa.pkl", "rb"))
    return D


def names(case):
    g = data()[case]
    for c in ("name", "State Abbreviation", "NAME"):
        if c in g.columns:
            return list(g[c].values)
    return [str(i) for i in range(len(g))]


# ------------------------------------------------------------------ runs
def run_current(case, stickiness=1.0, strength=0.3, coast_weight=30.0, cut=True, **_):
    """The library algorithm as it is on the branch (border cost 5 - 4k)."""
    from carto_flow import compact_coverage

    g = data()[case]
    t0 = time.perf_counter()
    out = compact_coverage(g, strength=strength, coast_weight=coast_weight, stickiness=stickiness, cut_thin_arms=cut)
    return np.asarray(out.geometry.values, dtype=object), time.perf_counter() - t0, {}


# ------------------------------------------------------------------ metrics
def pair_lengths(geoms, tol):
    b = shapely.boundary(np.asarray(geoms, dtype=object))
    tree = shapely.STRtree(b)
    i, j = tree.query(b, predicate="intersects")
    m = i < j
    out = {}
    for a, c in zip(i[m], j[m]):
        L = shapely.length(shapely.intersection(b[a], b[c]))
        if L > tol:
            out[(int(a), int(c))] = float(L)
    return out


def holes(geoms):
    u = shapely.union_all(np.asarray(geoms, dtype=object))
    return sum(len(p.interiors) for p in shapely.get_parts(u))


_cache = {}


def start_info(case):
    if case in _cache:
        return _cache[case]
    g = data()[case]
    geoms = np.asarray(g.geometry.values, dtype=object)
    tol = 0.002 * np.sqrt(shapely.area(geoms).mean())
    pl = pair_lengths(geoms, tol)
    _cache[case] = (geoms, tol, pl)
    return _cache[case]


def _dirs_from(J, line, d):
    """Unit vector from junction J along a line that ends at J, to the point at distance d along it."""
    c = np.asarray(line.coords)
    if np.hypot(*(c[0] - J)) > np.hypot(*(c[-1] - J)):
        line = shapely.reverse(line)
    L = line.length
    p = np.asarray(line.interpolate(min(d, 0.5 * L)).coords[0])
    v = p - J
    n = np.hypot(*v)
    return v / n if n > 0 else None


def junction_stats(geoms, border_cost=1.0):
    """Angles at the junctions of the output.

    Interior triple junctions (three regions): mean absolute deviation of the three angles from 120 degrees.
    Coast junctions (two regions and water): the angle occupied by water, and its deviation from the Young angle
    2 * arccos(cost / 2) (0 when cost >= 2). Directions are taken to the point at 0.04 * sqrt(mean area) along each
    line (or half the line if shorter).
    """
    geoms = np.asarray(geoms, dtype=object)
    n = len(geoms)
    s = np.sqrt(shapely.area(geoms).mean())
    tol = 1e-6 * s
    d = 0.04 * s
    bd = shapely.boundary(geoms)
    union = shapely.union_all(geoms)
    ub = union.boundary
    lines = []  # (phase a, phase b, LineString)
    tree = shapely.STRtree(bd)
    i, j = tree.query(bd, predicate="intersects")
    for a, c in zip(i[i < j], j[i < j]):
        x = shapely.line_merge(shapely.intersection(bd[a], bd[c]))
        for part in shapely.get_parts(x):
            if part.geom_type == "LineString" and part.length > tol:
                lines.append((int(a), int(c), part))
    for a in range(n):
        x = shapely.line_merge(shapely.intersection(bd[a], ub))
        for part in shapely.get_parts(x):
            if part.geom_type == "LineString" and part.length > tol:
                lines.append((int(a), n, part))
    ends = {}
    for k, (a, c, ln) in enumerate(lines):
        cs = np.asarray(ln.coords)
        if np.allclose(cs[0], cs[-1]):
            continue
        for p in (cs[0], cs[-1]):
            key = tuple(np.round(p / (1e-5 * s)).astype(np.int64))
            ends.setdefault(key, []).append((k, p))
    interior, coast = [], []
    young = 2 * np.degrees(np.arccos(min(border_cost / 2, 1.0)))
    for key, items in ends.items():
        ks = sorted({k for k, _ in items})
        if len(ks) != 3:
            continue
        J = items[0][1]
        phases = [set(lines[k][:2]) for k in ks]
        allp = set().union(*phases)
        if len(allp) != 3:
            continue
        vs = [_dirs_from(J, lines[k][2], d) for k in ks]
        if any(v is None for v in vs):
            continue
        ang = [np.arctan2(v[1], v[0]) for v in vs]
        order = np.argsort(ang)
        gaps = []
        for t in range(3):
            a1, a2 = ang[order[t]], ang[order[(t + 1) % 3]]
            g = (a2 - a1) % (2 * np.pi)
            # the phase between these two lines is the one they share
            shared = (phases[order[t]] & phases[order[(t + 1) % 3]]).pop()
            gaps.append((shared, np.degrees(g)))
        if n in allp:
            w = [g for p, g in gaps if p == n][0]
            coast.append((w, abs(w - young)))
        else:
            interior.append(np.mean([abs(g - 120) for _, g in gaps]))
    return dict(
        int_dev=float(np.mean(interior)) if interior else np.nan,
        n_int=len(interior),
        coast_water=float(np.median([c[0] for c in coast])) if coast else np.nan,
        coast_dev=float(np.mean([c[1] for c in coast])) if coast else np.nan,
        n_coast=len(coast),
    )


def arc_fit(geoms):
    """Median over interior borders longer than 0.15 sqrt(mean area) of the RMS distance from the best-fit circle,
    divided by the border length (0 for a circular arc or straight line)."""
    geoms = np.asarray(geoms, dtype=object)
    s = np.sqrt(shapely.area(geoms).mean())
    bd = shapely.boundary(geoms)
    tree = shapely.STRtree(bd)
    i, j = tree.query(bd, predicate="intersects")
    out = []
    for a, c in zip(i[i < j], j[i < j]):
        x = shapely.line_merge(shapely.intersection(bd[a], bd[c]))
        for part in shapely.get_parts(x):
            if part.geom_type != "LineString" or part.length < 0.15 * s:
                continue
            L = part.length
            P = np.asarray([part.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 40)])
            P = (P - P.mean(0)) / L
            A = np.column_stack([P[:, 0], P[:, 1], np.ones(len(P))])
            bvec = (P**2).sum(1)
            sol, *_ = np.linalg.lstsq(A, bvec, rcond=None)
            cx, cy = sol[0] / 2, sol[1] / 2
            r = np.sqrt(max(sol[2] + cx**2 + cy**2, 0))
            res_c = np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r
            # straight-line fit, for nearly straight borders where the circle fit is ill-conditioned
            u, sv, vt = np.linalg.svd(P - P.mean(0))
            res_l = (P - P.mean(0)) @ vt[1]
            out.append(min(np.sqrt(np.mean(res_c**2)), np.sqrt(np.mean(res_l**2))))
    return float(np.median(out)) if out else np.nan


def metrics(case, geoms, dt, border_cost=1.0, extra=None):
    g0, tol, pl0 = start_info(case)
    geoms = np.asarray(geoms, dtype=object)
    pl = pair_lengths(geoms, tol)
    area = shapely.area(geoms)
    per = shapely.length(geoms)
    u = shapely.union_all(geoms)
    coast = u.length
    borders = (per.sum() - coast) / 2
    comp = float(np.mean(4 * np.pi * area / per**2))
    a0 = shapely.area(g0)
    err = float(np.max(np.abs(area / a0 - 1)))
    disp = float(np.mean(shapely.distance(shapely.centroid(geoms), shapely.centroid(g0)) / np.sqrt(a0)))
    tree = shapely.STRtree(geoms)
    i, j = tree.query(geoms, predicate="intersects")
    m = i < j
    ov = float(sum(shapely.area(shapely.intersection(geoms[a], geoms[c])) for a, c in zip(i[m], j[m])) / a0.sum())
    valid = bool(np.all(shapely.is_valid(geoms)))
    lost = [p for p in pl0 if p not in pl]
    gained = [p for p in pl if p not in pl0]
    nparts = int(sum(len(shapely.get_parts(g)) for g in geoms))
    out = dict(
        borders=float(borders), coast=float(coast), comp=comp, disp=disp, err=err, overlap=ov, valid=valid,
        holes=holes(geoms), lost=len(lost), gained=len(gained), lostp=lost, gainedp=gained, npairs=len(pl), pl=pl,
        time=dt, nparts=nparts,
    )
    try:
        out.update(junction_stats(geoms, border_cost))
        out["arcfit"] = arc_fit(geoms)
    except Exception as e:  # noqa: BLE001
        out["jerr"] = repr(e)
    if extra:
        out.update(extra)
    return out


def compare(case, ga, gb):
    """IoU per region (mean, min) and Hausdorff distance per region in units of sqrt(mean area) (mean, max).

    The minimum IoU leaves out regions smaller than 1 % of the mean area (DC in the US: smaller than one mesh cell, its
    position is not resolved by any of the methods)."""
    g0, tol, _ = start_info(case)
    a0 = shapely.area(g0)
    s = np.sqrt(a0.mean())
    ga = np.asarray(ga, dtype=object)
    gb = np.asarray(gb, dtype=object)
    iou = shapely.area(shapely.intersection(ga, gb)) / shapely.area(shapely.union(ga, gb))
    hd = shapely.hausdorff_distance(ga, gb) / s
    big = a0 >= 0.01 * a0.mean()
    return float(iou.mean()), float(iou[big].min()), float(hd.mean()), float(hd.max())
