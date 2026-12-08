import time, warnings, pickle, os
from data import *
import carto_flow.compaction.problem as P
from carto_flow import compact_coverage

D = None
def data():
    global D
    if D is None: D = get()
    return D

CASES = {"sa": "sa", "us": "us", "eu": "eu"}

def targets_for(case, a):
    """areas * (1 + a*z), z fixed in [-1,1]; None for a == 0"""
    g = data()[case]
    if a == 0: return None
    rng = np.random.default_rng(7)
    z = rng.uniform(-1, 1, len(g))
    return (g.geometry.area.values * (1 + a * z))

def pair_lengths(geoms, tol):
    b = shapely.boundary(np.asarray(geoms, dtype=object))
    tree = shapely.STRtree(b)
    i, j = tree.query(b, predicate="intersects")
    m = i < j
    out = {}
    for a, c in zip(i[m], j[m]):
        L = shapely.length(shapely.intersection(b[a], b[c]))
        if L > tol: out[(int(a), int(c))] = float(L)
    return out

def holes(geoms):
    u = shapely.union_all(np.asarray(geoms, dtype=object))
    n = 0
    for p in shapely.get_parts(u):
        n += len(p.interiors)
    return n

def run(case, stickiness=1.0, strength=0.3, coast_weight=30.0, allow_split=False, cut=True, tgt=0.0, old=False):
    g = data()[case]
    P.MAX_BORDER_COST = 2.0 if old else 5.0
    t = targets_for(case, tgt)
    t0 = time.time()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        out = compact_coverage(g, strength=strength, coast_weight=coast_weight, stickiness=stickiness,
                               allow_split=allow_split, cut_thin_arms=cut, target_areas=t)
    dt = time.time() - t0
    return out.geometry.values, dt, [str(x.message)[:80] for x in w]

_cache = {}
def start_info(case):
    if case in _cache: return _cache[case]
    g = data()[case]
    geoms = np.asarray(g.geometry.values, dtype=object)
    tol = 0.002 * np.sqrt(shapely.area(geoms).mean())
    pl = pair_lengths(geoms, tol)
    _cache[case] = (geoms, tol, pl)
    return _cache[case]

def metrics(case, geoms, dt, tgt=0.0):
    g0, tol, pl0 = start_info(case)
    geoms = np.asarray(geoms, dtype=object)
    pl = pair_lengths(geoms, tol)
    area = shapely.area(geoms); per = shapely.length(geoms)
    u = shapely.union_all(geoms)
    coast = u.length
    borders = (per.sum() - coast) / 2
    comp = float(np.mean(4 * np.pi * area / per**2))
    t = targets_for(case, tgt)
    a0 = shapely.area(g0)
    if t is None: tt = a0
    else: tt = t / t.sum() * a0.sum()
    err = float(np.max(np.abs(area / tt - 1)))
    disp = float(np.mean(shapely.distance(shapely.centroid(geoms), shapely.centroid(g0)) / np.sqrt(a0)))
    # overlap: pairwise intersection area
    tree = shapely.STRtree(geoms); i, j = tree.query(geoms, predicate="intersects"); m = i < j
    ov = float(sum(shapely.area(shapely.intersection(geoms[a], geoms[c])) for a, c in zip(i[m], j[m])) / a0.sum())
    lost = [p for p in pl0 if p not in pl]; gained = [p for p in pl if p not in pl0]
    return dict(borders=float(borders), coast=float(coast), comp=comp, disp=disp, err=err, overlap=ov,
                holes=holes(geoms), lost=len(lost), gained=len(gained), lostp=lost, gainedp=gained,
                npairs=len(pl), pl=pl, time=dt)

def compare(case, ga, gb):
    """IoU / Hausdorff per region (Hausdorff normalized by sqrt(mean area))"""
    g0, tol, _ = start_info(case)
    s = np.sqrt(shapely.area(g0).mean())
    ga = np.asarray(ga, dtype=object); gb = np.asarray(gb, dtype=object)
    iou = shapely.area(shapely.intersection(ga, gb)) / shapely.area(shapely.union(ga, gb))
    hd = shapely.hausdorff_distance(ga, gb) / s
    return float(iou.mean()), float(iou.min()), float(hd.mean()), float(hd.max())
