"""Figures and numbers of the study of Voronoi cells on thin shapes (issue 499).

Run from a carto-flow checkout: uv run python make_figures.py
Uses bundled data only. Writes michigan.png, states.png, states_zoom.png, asia_zoom.png, world_zoom.png,
districts.png and measure.png next to this file and prints one row of numbers per input and variant.
The county numbers of the page are not produced here (20,000 sites, several minutes per variant).
The "several sites" variant is a prototype that uses private modules of the library.
"""

import os
import warnings

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely
import shapely.affinity
from scipy.sparse import coo_matrix

from carto_flow import data
from carto_flow.geo_utils.interior import central_points
from carto_flow.voronoi_cartogram import RasterBackend, VoronoiOptions, create_voronoi_cartogram
from carto_flow.voronoi_cartogram._clip import clip_together
from carto_flow.voronoi_cartogram._dual import ascend, damped_solve
from carto_flow.voronoi_cartogram.api import _premorph
from carto_flow.voronoi_cartogram.fields._base import drop_sliver_holes
from carto_flow.voronoi_cartogram.fields._power import ClippedPowerDiagram

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))


def pieces(gdf, name, frac=0.05, only=None):
    """One row per landmass of >= frac of the region area; small parts join the nearest."""
    rows = []
    for _, r in gdf.iterrows():
        parts = shapely.get_parts(r.geometry)
        a = shapely.area(parts)
        big = np.flatnonzero(a >= frac * a.sum())
        if only is not None and r[name] not in only:
            big = [int(a.argmax())]
        groups = {b: [parts[b]] for b in big}
        for i in range(len(parts)):
            if i not in groups:
                d = [shapely.distance(parts[i], parts[b]) for b in big]
                groups[big[int(np.argmin(d))]].append(parts[i])
        for b, g in groups.items():
            rr = r.copy()
            rr.geometry = shapely.union_all(g)
            rr["share_land"] = shapely.area(rr.geometry) / a.sum()
            rows.append(rr)
    return gpd.GeoDataFrame(rows, crs=gdf.crs).reset_index(drop=True)


def load(key):
    if key.startswith("states"):
        g = data.load_us_census()
    elif key == "michigan2":
        g = data.load_us_census()
        c = data.load_us_census(level="county")
        mc = c[c["State Name"] == "Michigan"]
        st = g[g["State Name"] == "Michigan"].iloc[0]
        parts = shapely.get_parts(st.geometry)
        a = shapely.area(parts)
        order = np.argsort(a)[::-1]
        lower, upper = None, None
        cand = [parts[order[0]], parts[order[1]]]
        lower, upper = sorted(cand, key=lambda p: p.centroid.y)
        gl = [[lower], [upper]]
        for i in order[2:]:
            d = [shapely.distance(parts[i], lower), shapely.distance(parts[i], upper)]
            gl[int(np.argmin(d))].append(parts[i])
        geoms = [shapely.union_all(x) for x in gl]
        pop = np.zeros(2)
        for _, r in mc.iterrows():
            pt = r.geometry.representative_point()
            pop[int(np.argmin([shapely.distance(pt, x) for x in geoms]))] += r.Population
        pop *= st.Population / pop.sum()
        rows = []
        for k, (nm, geo) in enumerate(zip(["Michigan lower", "Michigan upper"], geoms)):
            rr = st.copy()
            rr.geometry = geo
            rr.Population = pop[k]
            rr["State Name"] = nm
            rows.append(rr)
        g = gpd.GeoDataFrame(
            pd.concat([g[g["State Name"] != "Michigan"], gpd.GeoDataFrame(rows, crs=g.crs)]), crs=g.crs
        ).reset_index(drop=True)
    elif key.startswith("districts"):
        g = data.load_us_census(level="congressional_district")
    elif key.startswith("counties"):
        g = data.load_us_census(level="county")
    elif key.startswith("world"):
        g = data.load_world()
        g = g[g["name"] != "Antarctica"]
        g = g.to_crs("EPSG:8857").reset_index(drop=True)
        g.geometry = shapely.make_valid(g.geometry.values)
    elif key.startswith("asia"):
        g = data.load_world()
        g = g[g.continent.isin(["Asia", "Oceania"])].to_crs("EPSG:8857").reset_index(drop=True)
        g.geometry = shapely.make_valid(g.geometry.values)
        g = pieces(g, "name")
    nm = "State Name" if "State Name" in g else "name"
    if key.startswith("districts"):
        nm = "District Name"
    if key.startswith("counties"):
        nm = "County Name"
    g["label"] = g[nm].astype(str)
    if key.startswith("asia"):
        w = np.sqrt(g.geometry.area.values)
    elif key.endswith("_eq"):
        w = np.ones(len(g))
    elif key.startswith("world"):
        w = g.pop_est.values.astype(float)
    else:
        w = g.Population.values.astype(float)
    return g, np.maximum(w, 1e-9 * w.sum())


def run(geoms, w, crs, anchor=None, res=300, n_iter=30):
    """Current planar method on given (already morphed or not) shapes."""
    g = gpd.GeoDataFrame(geometry=list(geoms), crs=crs)
    r = create_voronoi_cartogram(
        g,
        weights=w,
        backend=RasterBackend(resolution=res, generator_anchor=anchor),
        options=VoronoiOptions(n_iter=n_iter),
        validate=False,
        projection=None,
    )
    return r


def disk_cover(geoms):
    from carto_flow.geo_utils.interior import central_points

    p = central_points(geoms)
    r = np.sqrt(shapely.area(geoms) / np.pi)
    disks = shapely.buffer(shapely.points(p), r, quad_segs=32)
    return shapely.area(shapely.intersection(disks, geoms)) / shapely.area(geoms)


def measure(geoms, cells, w):
    cells = shapely.make_valid(np.asarray(cells, dtype=object))
    a = shapely.area(geoms)
    inter = shapely.area(shapely.intersection(geoms, cells))
    c = inter / a
    tgt = w / w.sum() * shapely.area(shapely.union_all(cells))
    err = np.abs(shapely.area(cells) / tgt - 1)
    return dict(cov=c, disk=disk_cover(geoms), err=err)


def samples(geom, target=600):
    minx, miny, maxx, maxy = geom.bounds
    h = np.sqrt(geom.area / target)
    for _ in range(8):
        x = np.arange(minx + h / 2, maxx, h)
        y = np.arange(miny + h / 2, maxy, h)
        if len(x) * len(y) > 200000:
            break
        X, Y = np.meshgrid(x, y)
        m = shapely.contains_xy(geom, X.ravel(), Y.ravel())
        if m.sum() >= target / 3:
            return np.column_stack([X.ravel()[m], Y.ravel()[m]])
        h /= 1.6
    p = shapely.get_coordinates(shapely.point_on_surface(geom))
    return p


def kmeans(x, k, it=30):
    c = [x[((x - x.mean(0)) ** 2).sum(1).argmin()]]
    d = ((x - c[0]) ** 2).sum(1)
    for _ in range(k - 1):
        c.append(x[d.argmax()])
        d = np.minimum(d, ((x - c[-1]) ** 2).sum(1))
    c = np.array(c)
    for _ in range(it):
        d2 = ((x[:, None] - c[None]) ** 2).sum(2)
        lab = d2.argmin(1)
        new = np.array([x[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
        if np.allclose(new, c):
            break
        c = new
    return c, float(((x[:, None] - c[None]) ** 2).sum(2).min(1).mean())


def sites_for(geoms, tau=1.3, kmax=12, fixed_k=None):
    """Sites of each region: smallest k whose pieces are as compact as tau (disk = 1)."""
    geoms = np.asarray(geoms, dtype=object)
    centre = central_points(geoms)
    P, o = [], []
    for i, g in enumerate(geoms):
        x = samples(g)
        k = 1
        best = None
        if len(x) > 3:
            for k in range(1, kmax + 1):
                if fixed_k and k != fixed_k:
                    continue
                c, md = kmeans(x, k)
                best = c
                if not fixed_k and 2 * np.pi * k * md / g.area <= tau:
                    break
        if best is None or len(best) == 1:
            best = centre[i : i + 1]
        P.append(best)
        o += [i] * len(best)
    return np.vstack(P), np.array(o)


class MultiPower:
    def __init__(self, boundary, owner, n):
        self.D = ClippedPowerDiagram(boundary)
        self.o = owner
        self.n = n

    def diag(self, P, lam):
        d = self.D._diagram(P, lam[self.o])
        d.A = np.bincount(self.o, weights=d.areas, minlength=self.n)
        return d

    def fit(self, P, targets, lam, rtol=0.01, iters=100):
        P = self.D._separate_duplicates(P)
        o, n = self.o, self.n
        first = np.r_[True, o[1:] != o[:-1]]
        start = np.flatnonzero(first)

        def revive(lam, d):
            for _ in range(8):
                e = np.flatnonzero(d.A <= 0)
                if not len(e):
                    break
                lam = lam.copy()
                for i in e:
                    mine = P[o == i]
                    d2 = ((mine[:, None] - P[None]) ** 2).sum(2)
                    d2[:, o == i] = np.inf
                    floor = (lam[o][None] - d2).max(1).min()
                    lam[i] = max(lam[i], floor) + 0.5 * targets[i] / np.pi
                d = self.diag(P, lam)
            return lam, d

        def direction(d, damping):
            keep = o[d.edge_i] != o[d.edge_j]
            i, j = d.edge_i[keep], d.edge_j[keep]
            c = d.edge_len[keep] / (2 * np.maximum(np.linalg.norm(P[i] - P[j], axis=1), 1e-300))
            a, b = o[i], o[j]
            H = coo_matrix((np.r_[-c, -c, c, c], (np.r_[a, b, a, b], np.r_[b, a, a, b])), shape=(n, n)).tocsr()
            return damped_solve(H, targets - d.A, damping)

        lam, d = revive(lam, self.diag(P, lam))
        lam, d, ok = ascend(
            lam,
            d,
            iterations=iters,
            direction=direction,
            trial=lambda l, s, t: (l + t * s, self.diag(P, l + t * s)),
            target=targets,
            areas=lambda d: d.A,
            done=lambda l, d: bool(np.max(np.abs(targets - d.A) / targets) <= rtol),
            after=lambda l0, d0, l1, d1: revive(l1, d1),
            halvings=3,
        )
        return lam, d, ok

    def cells(self, d):
        return clip_together(d.raw, self.o, self.n, self.D.boundary)


def multi_run(geoms, w, tau=1.3, anchor=1.0, n_iter=30, fixed_k=None, kmax=12, sites=None):
    geoms = np.asarray(geoms, dtype=object)
    boundary = shapely.union_all(geoms)
    from carto_flow.voronoi_cartogram.fields._base import drop_sliver_holes

    boundary = drop_sliver_holes(boundary)
    P, o = sites if sites else sites_for(geoms, tau, kmax, fixed_k)
    n = len(geoms)
    mp = MultiPower(boundary, o, n)
    t = w / w.sum() * boundary.area
    lam = np.zeros(n)
    P0 = P.copy()
    if anchor < 1.0:
        for _ in range(n_iter):
            lam, d, _ok = mp.fit(P, t, lam, rtol=0.05, iters=3)
            cl = d.raw
            clip = shapely.intersection(cl, boundary)
            cen = shapely.get_coordinates(shapely.centroid(np.where(shapely.is_empty(clip), shapely.points(P), clip)))
            P = (1 - anchor) * cen + anchor * P0
    lam, d, ok = mp.fit(P, t, lam)
    return mp.cells(d), P, o, ok


def extra(g, geoms, cells):
    cells = shapely.make_valid(np.asarray(cells, dtype=object))
    np_ = lambda a: np.array([sum(p.area > 0.005 * x.area for p in shapely.get_parts(x)) for x in a])
    split = int((np_(cells) > np_(geoms)).sum())
    tree = shapely.STRtree(geoms)
    tol = 1e-4 * np.sqrt(shapely.area(geoms).sum())
    i, j = tree.query(geoms, predicate="dwithin", distance=tol)
    m = i < j
    i, j = i[m], j[m]
    kept = float(np.mean(shapely.distance(cells[i], cells[j]) <= tol))
    length = float(shapely.length(cells).sum() / (2 * np.sqrt(np.pi * shapely.area(cells))).sum())
    return split, kept, length


def shifted(geoms, cells):
    cells = shapely.make_valid(np.asarray(cells, dtype=object))
    mv = np.array(
        [
            shapely.affinity.translate(c, s.centroid.x - c.centroid.x, s.centroid.y - c.centroid.y) if c.area > 0 else c
            for c, s in zip(cells, geoms)
        ],
        dtype=object,
    )
    return shapely.area(shapely.intersection(mv, geoms)) / shapely.area(geoms)


pal = plt.get_cmap("tab20")


def colors(g):
    # greedy coloring so neighbors differ
    geoms = np.asarray(g.geometry.values, dtype=object)
    i, j = shapely.STRtree(geoms).query(geoms, predicate="dwithin", distance=1000)
    col = [-1] * len(geoms)
    for k in range(len(geoms)):
        used = {col[b] for b in j[i == k] if b != k}
        col[k] = next(c for c in [0, 2, 4, 8, 10, 12, 14, 16, 18, 1, 3, 5, 9, 11, 13, 15] if c not in used)
    return [pal(c) for c in col]


def draw(ax, geoms, col, hi=(), outline=None, box=None, title=""):
    gpd.GeoSeries(shapely.make_valid(np.asarray(geoms, dtype=object))).plot(
        ax=ax, color=col, edgecolor="white", linewidth=0.7, alpha=0.85
    )
    if outline is not None and len(hi):
        gpd.GeoSeries(outline[list(hi)]).boundary.plot(ax=ax, color="black", linewidth=1.4)
    ax.set_title(title, fontsize=9)
    ax.set_axis_off()
    ax.set_aspect("equal")
    if box is not None:
        ax.set_xlim(box[0], box[2])
        ax.set_ylim(box[1], box[3])


def boxof(geoms, idx, pad=0.25, square=True):
    b = shapely.total_bounds(geoms[list(idx)])
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    r = max(b[2] - b[0], b[3] - b[1]) * (0.5 + pad)
    return (cx - r, cy - r, cx + r, cy + r)


NAMES = [
    ("anchor0.25", "current (anchor 0.25)"),
    ("anchor1.0", "fixed generators (anchor 1)"),
    ("multi_2.0_1.0", "several sites, tau 2.0"),
    ("multi_1.3_1.0", "several sites, tau 1.3"),
    ("multi_1.1_1.0", "several sites, tau 1.1"),
]


VARIANTS = ["flow", "anchor0.25", "anchor1.0", "multi_2.0", "multi_1.3", "multi_1.1"]
NAMES = {
    "anchor0.25": "current (anchor 0.25)",
    "anchor1.0": "fixed generators (anchor 1)",
    "multi_2.0": "several sites, tau 2.0",
    "multi_1.3": "several sites, tau 1.3",
    "multi_1.1": "several sites, tau 1.1",
}
SHORT = ["anchor0.25", "anchor1.0", "multi_1.3"]
STATE = {}


def compute(key, names):
    g, w = load(key)
    _, geoms = _premorph(g, w, True)
    geoms = np.asarray(geoms, dtype=object)
    results = {}
    for name in names:
        n_sites = len(geoms)
        if name == "flow":
            cells = geoms
        elif name.startswith("anchor"):
            cells = run(geoms, w, g.crs, anchor=float(name[6:])).cells
        else:
            cells, _, owner, _ = multi_run(geoms, w, tau=float(name.split("_")[1]))
            n_sites = len(owner)
        cells = np.asarray(cells, dtype=object)
        m = measure(geoms, cells, w)
        s = shifted(geoms, cells)
        results[name] = (cells, m)
        c, d = m["cov"], m["disk"]
        split, adj, outline = extra(g, geoms, cells)
        print(
            f"{key:10s} {name:11s} sites {n_sites:5d}  median cover {np.median(c):.2f}  thin median "
            f"{np.median(c[d < 0.6]):.2f}  c<0.4 {(c < 0.4).sum():3d}  s<0.5 {(s < 0.5).sum():3d}  "
            f"neighbors kept {adj:.2f}  split {split:3d}  outline {outline:.2f}",
            flush=True,
        )
    STATE[key] = (g, geoms, w, results)


def figure(key, rows, out, names):
    g, geoms, _, results = STATE[key]
    col = colors(g)
    inp = np.asarray(g.geometry.values, dtype=object)
    labels = list(g.label)
    n = 2 + len(names)
    fig, axes = plt.subplots(len(rows), n, figsize=(2.9 * n, 2.9 * len(rows) + 0.3), squeeze=False)
    for axs, (title, marked, zoom) in zip(axes, rows):
        hi = [labels.index(h) for h in marked]
        zi = None if zoom is None else [labels.index(h) for h in zoom]
        draw(axs[0], inp, col, hi, inp, None if zi is None else boxof(inp, zi), f"{title}: input")
        box = None if zi is None else boxof(geoms, zi)
        draw(axs[1], geoms, col, hi, geoms, box, "after premorph (target shapes)")
        for ax, name in zip(axs[2:], names):
            cells, m = results[name]
            cover = " ".join(f"{m['cov'][i] * 100:.0f}%" for i in hi[:4])
            title_ = f"{NAMES[name]}\ncovered: {cover}" if hi else NAMES[name]
            draw(ax, cells, col, hi, geoms, box, title_)
    plt.tight_layout()
    plt.savefig(os.path.join(HERE, out), dpi=110)
    plt.close()


def off_main(shape, cell):
    """Cell area outside as many of its largest parts as the shape has."""
    cell = shapely.make_valid(cell)
    k = max(1, int((shapely.area(shapely.get_parts(shape)) > 0.005 * shape.area).sum()))
    return np.sort(shapely.area(shapely.get_parts(cell)))[::-1][k:].sum()


def main():
    for key in ("states", "michigan2", "asia", "world"):
        compute(key, VARIANTS)
    compute("districts", SHORT)
    every = [v for v in VARIANTS if v != "flow"]
    figure(
        "michigan2",
        [("Michigan, two rows", ["Michigan upper"], ["Michigan upper", "Michigan lower"])],
        "michigan.png",
        every,
    )
    figure("states", [("US states", [], None)], "states.png", every)
    figure(
        "states",
        [
            ("West", ["Oregon", "Idaho", "Nevada"], ["Oregon", "Idaho", "Nevada", "Washington"]),
            ("Northeast", ["Delaware", "Vermont"], ["Delaware", "Vermont", "Massachusetts", "Maryland"]),
            (
                "South",
                ["Oklahoma", "Arkansas", "West Virginia"],
                ["Oklahoma", "Arkansas", "West Virginia", "Tennessee"],
            ),
        ],
        "states_zoom.png",
        every,
    )
    japan = [x for x in STATE["asia"][0].label if x.startswith("Japan")]
    figure(
        "asia",
        [
            ("Vietnam, Laos", ["Vietnam", "Laos"], ["Vietnam", "Laos", "Cambodia"]),
            ("Japan, Korea", japan[:2] + ["North Korea"], japan + ["North Korea", "South Korea"]),
        ],
        "asia_zoom.png",
        every,
    )
    figure(
        "world",
        [
            ("Chile, Argentina", ["Chile", "Argentina"], ["Chile", "Argentina"]),
            ("Norway, Sweden", ["Norway", "Sweden"], ["Norway", "Sweden", "Finland"]),
        ],
        "world_zoom.png",
        SHORT,
    )
    g, geoms, _, results = STATE["districts"]
    off = [off_main(s, c) for s, c in zip(geoms, results["multi_1.3"][0])]
    share = np.array(off) / shapely.area(results["multi_1.3"][0])
    print("districts with more than 5 % of the cell in detached pieces (tau 1.3):", int((share > 0.05).sum()))
    worst = g.label.iat[int(np.argmax(off))]
    figure("districts", [("Districts", [worst], [worst])], "districts.png", SHORT)

    keys = ("states", "asia", "world")
    fig, axes = plt.subplots(len(keys), 3, figsize=(10, 9.3), sharex=True, sharey=True)
    for axs, key in zip(axes, keys):
        for ax, name in zip(axs, SHORT):
            m = STATE[key][3][name][1]
            ax.scatter(m["disk"], m["cov"], s=10)
            ax.plot([0, 1], [0, 1], color="gray", lw=0.6)
            ax.axhline(0.4, color="red", lw=0.6)
            ax.axvline(0.6, color="red", lw=0.6, ls=":")
            ax.set_title(f"{key}: {NAMES[name]}", fontsize=9)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1.02)
    for ax in axes[-1]:
        ax.set_xlabel("disk cover d (1 = compact)")
    for ax in axes[:, 0]:
        ax.set_ylabel("cover c")
    plt.tight_layout()
    plt.savefig(os.path.join(HERE, "measure.png"), dpi=110)


if __name__ == "__main__":
    main()
