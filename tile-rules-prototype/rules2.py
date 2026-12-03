"""Prototype: enforce layout rules on a finished one-tile-per-region result of the tiles layout.

Rules, each derived from the input map without parameters:
  bridge   a border whose removal separates the neighbor graph must touch
  piece    the tiles of one landmass form one piece
  apart    tiles of different landmasses do not touch

Search: swaps, relocations and rigid shifts of region blocks, accepted when
100 * violation + current contact energy drops.

    uv run python rules2.py             # development maps (the five and North America)
    uv run python rules2.py ny ca       # unseen maps, fixed before the code was run

Second round: neighbors must not point more than 90 degrees away from their true direction ("opposite"),
and no region may move more than 2 tile steps farther from its centroid than in the starting layout.
"""
import sys, warnings, time
from pathlib import Path
import numpy as np, shapely
sys.path.insert(0, str(Path(__file__).parent.parent / "tile-layout-pr"))
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
from scipy.sparse import csr_array
from scipy.sparse.csgraph import connected_components, shortest_path
from scipy.spatial import cKDTree
import compare as C
from carto_flow.data import load_world
from carto_flow.symbol_cartogram import TileLayout, GridBasedLayout, create_symbol_cartogram
from carto_flow.symbol_cartogram.layouts.tiles._allocation import land_parts

HERE = Path(__file__).parent
CRS = {"s-america": ("South America", "ESRI:102033"), "asia": ("Asia", "ESRI:102025"),
       "n-america": ("North America", "ESRI:102008")}


def load(case):
    if case in ("ny", "ca"):
        from carto_flow.data import load_us_census
        state = {"ny": "New York", "ca": "California"}[case]
        d = load_us_census(level="congressional_district", population=True, contiguous_only=True, simplify=1000)
        d = d[d["State Name"] == state].to_crs("ESRI:102003").reset_index(drop=True)
        return dict(gdf=d, unit_of_geom=np.arange(len(d)), labels=[str(i) for i in range(len(d))], plain=True)
    if case in ("states", "europe", "africa"):
        return C.load_case(case)
    name, crs = CRS[case]
    w = load_world()
    g = w[w.continent == name].to_crs(crs).reset_index(drop=True)
    return dict(gdf=g, unit_of_geom=np.arange(len(g)), labels=C.short_labels(g["name"]), plain=True)


class Map:
    def __init__(self, data, tr):
        self.geoms = C.unit_geometries(data)
        self.n = n = len(self.geoms)
        self.cen = np.asarray(tr.centers)
        m = len(self.cen)
        adj = tr.adjacency.tocsr()
        adj = ((adj + adj.T) != 0).tocsr()
        self.A = adj.toarray().astype(bool)
        self.nb = [np.flatnonzero(self.A[t]) for t in range(m)]
        self.H = shortest_path(csr_array(self.A), unweighted=True, directed=False)
        self.step = float(np.median(cKDTree(self.cen).query(self.cen, k=2)[0][:, 1]))
        self.tg = np.array([g.centroid.coords[0] for g in self.geoms])
        P = [(p[0], p[1]) for p in C.find_bordering_pairs(self.geoms)]
        self.P = np.array(P).reshape(-1, 2)
        self.W = np.zeros((n, n), bool)
        for a, b in P:
            self.W[a, b] = self.W[b, a] = True
        base = connected_components(csr_array(self.W), directed=False)[0]
        self.bridges, self.sides = [], []
        for a, b in P:
            W = self.W.copy(); W[a, b] = W[b, a] = False
            k, lab = connected_components(csr_array(W), directed=False)
            if k > base:
                one, two = np.flatnonzero(lab == lab[a]), np.flatnonzero(lab == lab[b])
                self.bridges.append((a, b))
                self.sides.append((one, a, b) if len(one) <= len(two) else (two, b, a))
        parts, self.part = land_parts(self.geoms)
        self.members = [np.flatnonzero(self.part == j) for j in range(len(parts))]
        self.k_pocket = max(map(len, self.nb)) // 2 + 1

    def pieces(self, T, j):
        g = self.members[j]
        if len(g) < 2:
            return [g]
        k, lab = connected_components(csr_array(self.A[np.ix_(T[g], T[g])]), directed=False)
        return sorted((g[lab == i] for i in range(k)), key=len, reverse=True)

    def violations(self, T):
        """Counts of broken bridges, extra pieces and touching foreign pairs, and a graded total."""
        counts, graded = [0, 0, 0, 0], 0.0
        d = self.tg[self.P[:, 1]] - self.tg[self.P[:, 0]]
        e = self.cen[T[self.P[:, 1]]] - self.cen[T[self.P[:, 0]]]
        cos = (d * e).sum(1) / np.maximum(np.linalg.norm(d, axis=1) * np.linalg.norm(e, axis=1), 1e-12)
        counts[3] = int((cos <= 0).sum()); graded += float((1 - cos[cos <= 0]).sum())
        for a, b in self.bridges:
            h = self.H[T[a], T[b]]
            if h > 1:
                counts[0] += 1; graded += 1 + 0.25 * (min(h, 8) - 1)
        for j in range(len(self.members)):
            pc = self.pieces(T, j)
            for p in pc[1:]:
                counts[1] += 1; graded += 1 + 0.25 * (min(self.H[np.ix_(T[p], T[pc[0]])].min(), 8) - 1)
        foreign = np.triu(self.A[np.ix_(T, T)] & (self.part[:, None] != self.part[None, :])).sum()
        counts[2] = int(foreign); graded += float(foreign)
        return counts, graded

    def energy(self, T):
        disp = 0.5 * np.linalg.norm(self.cen[T] - self.tg, axis=1).sum() / self.step
        h = self.H[T[self.P[:, 0]], T[self.P[:, 1]]]
        gap = 0.5 * np.minimum((h - 1) ** 2, 9).sum()
        false = 0.5 * np.triu(self.A[np.ix_(T, T)] & ~self.W, 1).sum()
        used = np.zeros(len(self.cen), bool); used[T] = True
        pockets = ((self.A[:, used].sum(1) >= self.k_pocket) & ~used).sum()
        return disp + gap + false + pockets

    def score(self, T):
        if np.any(np.linalg.norm(self.cen[T] - self.tg, axis=1) / self.step > self.limit + 1e-9):
            return np.inf
        return 100 * self.violations(T)[1] + self.energy(T)

    # ---- moves
    def shift(self, T, block, g, u):
        """Rigidly shift *block* so that region g lands on tile u; others take the vacated or nearest free tiles."""
        vec = self.cen[u] - self.cen[T[g]]
        want = self.cen[T[block]] + vec
        d = np.linalg.norm(self.cen[None, :, :] - want[:, None, :], axis=2)
        new = d.argmin(1)
        if d[np.arange(len(block)), new].max() > 0.1 * self.step or len(set(new.tolist())) < len(block):
            return None
        T2 = T.copy(); T2[block] = new
        inblock = np.zeros(self.n, bool); inblock[block] = True
        pushed = np.flatnonzero(~inblock & np.isin(T, new))
        taken = set(T2[~np.isin(np.arange(self.n), pushed)].tolist())
        for h in pushed:
            free = np.array([t for t in range(len(self.cen)) if t not in taken])
            vac = free[np.isin(free, T[block])]
            pool = vac if len(vac) else free
            cost = np.linalg.norm(self.cen[pool] - self.cen[T[h]], axis=1)
            T2[h] = pool[cost.argmin()]; taken.add(int(T2[h]))
        return T2

    def blocks(self, T):
        """Candidate shifts that address a violation."""
        for (a, b), (side, inner, outer) in zip(self.bridges, self.sides):
            if self.H[T[a], T[b]] > 1:
                for u in self.nb[T[outer]]:
                    yield side, inner, u
        for j, g in enumerate(self.members):
            pc = self.pieces(T, j)
            for p in pc[1:]:
                d = self.H[np.ix_(T[p], T[pc[0]])]
                i, k = np.unravel_index(d.argmin(), d.shape)
                for u in self.nb[T[pc[0][k]]]:
                    yield p, p[i], u
        touch = self.A[np.ix_(T, T)] & (self.part[:, None] != self.part[None, :])
        for j in sorted({int(self.part[g]) for g in np.flatnonzero(touch.any(1))}):
            g = self.members[j]
            if len(g) <= self.n // 2:
                for u in np.flatnonzero((self.H[T[g[0]]] <= 3) & (self.H[T[g[0]]] > 0)):
                    yield g, g[0], u

    def repair(self, T, sweeps=30):
        T = T.copy(); self.limit = np.linalg.norm(self.cen[T] - self.tg, axis=1) / self.step + 2.0; best = self.score(T)
        for _ in range(sweeps):
            moved = False
            for block, g, u in list(self.blocks(T)):
                T2 = self.shift(T, np.asarray(block), g, u)
                if T2 is not None and (s := self.score(T2)) < best - 1e-9:
                    T, best, moved = T2, s, True
            for g in range(self.n):
                for u in np.flatnonzero((self.H[T[g]] <= 3) & (self.H[T[g]] > 0)):
                    T2 = T.copy()
                    other = np.flatnonzero(T == u)
                    if len(other):
                        T2[other[0]] = T[g]
                    T2[g] = u
                    if (s := self.score(T2)) < best - 1e-9:
                        T, best, moved = T2, s, True
            if not moved:
                break
        return T


def tiles_of(lr, n):
    cen = np.asarray(lr.tiling_result.centers)
    t = cKDTree(cen).query(np.array([x.position for x in lr.transforms]))[1]
    T = np.empty(n, int)
    T[np.arange(n) if lr.source_indices is None else np.asarray(lr.source_indices)] = t
    return T


def report(mp, T):
    u = np.full(len(mp.cen), -1); u[T] = np.arange(mp.n)
    A = mp.A[np.ix_(T, T)]
    true = mp.W
    d = mp.tg[mp.P[:, 1]] - mp.tg[mp.P[:, 0]]; e = mp.cen[T[mp.P[:, 1]]] - mp.cen[T[mp.P[:, 0]]]
    i, k = np.triu_indices(mp.n, 1)
    d2 = mp.tg[k] - mp.tg[i]; e2 = mp.cen[T[k]] - mp.cen[T[i]]
    order = float(((d2 * e2).sum(1) <= 0).mean())
    return dict(order=order, u=u, v=mp.violations(T)[0], touch=(A & true).sum() / true.sum(), false=int(np.triu(A & ~true, 1).sum()),
                wrong=float(((d * e).sum(1) <= 0).mean()),
                disp=float(np.linalg.norm(mp.cen[T] - mp.tg, axis=1).mean() / mp.step),
                detached=int((true.any(1) & ~(A & true).any(1)).sum()))


def line(r):
    return (f"broken bridge/piece/apart/opposite {r['v'][0]}/{r['v'][1]}/{r['v'][2]}/{r['v'][3]}  all-pair order error {r['order']:.3f}  touch {r['touch']:.2f}  false {r['false']}  "
            f"wrong dir {r['wrong']:.2f}  disp {r['disp']:.2f}  detached {r['detached']}")


def draw(ax, mp, data, tr, T, r, title):
    C.draw(ax, r["u"], tr, mp.geoms, data["labels"], f"{title}\n{line(r)}", 5.5)
    bad = set()
    for a, b in mp.bridges:
        if mp.H[T[a], T[b]] > 1:
            bad |= {a, b}
    for j in range(len(mp.members)):
        for p in mp.pieces(T, j)[1:]:
            bad |= set(p.tolist())
    A = mp.A[np.ix_(T, T)] & (mp.part[:, None] != mp.part[None, :])
    bad |= set(np.flatnonzero(A.any(1)).tolist())
    for a, b in mp.P:
        if np.dot(mp.cen[T[b]] - mp.cen[T[a]], mp.tg[b] - mp.tg[a]) <= 0:
            bad |= {a, b}
    for g in bad:
        ax.plot(*tr.polygons[T[g]].exterior.xy, color="red", lw=2.2, zorder=6)


if __name__ == "__main__":
    cases = sys.argv[1:] or ["states", "europe", "africa", "s-america", "asia", "n-america"]
    fig, axes = plt.subplots(len(cases), 4, figsize=(25, 5.8 * len(cases)), squeeze=False)
    from carto_flow.symbol_cartogram.layouts.tiles import _descent as D
    import carto_flow.symbol_cartogram.layouts.tiles as T_
    original = D.contact_descent

    def use(f):
        D.contact_descent = f
        if hasattr(T_, "contact_descent"):
            T_.contact_descent = f

    for axr, case in zip(axes, cases):
        data = load(case)
        runs = []
        for name, lay, f in (
            ("tiles default", TileLayout(), original),
            ("no descent", TileLayout(), lambda tile_of, *a, **k: tile_of.copy()),
            ("grid", GridBasedLayout(tiling="hexagon"), original),
        ):
            use(f)
            lr = create_symbol_cartogram(data["gdf"], layout=lay, show_progress=False).layout_result
            mp = Map(data, lr.tiling_result)
            runs.append((name, mp, lr.tiling_result, tiles_of(lr, mp.n)))
        use(original)
        new = []
        for label, k in (("tiles + rules", 0), ("rules replace descent", 1)):
            _, mp, tr, T = runs[k]
            t0 = time.perf_counter(); T2 = mp.repair(T); dt = time.perf_counter() - t0
            new.append((f"{label} ({dt:.0f} s)", mp, tr, T2))
        runs = [runs[0], *new, runs[2]]
        out = [(nm, m, t, x, report(m, x)) for nm, m, t, x in runs]
        box = np.array([shapely.union_all([t.polygons[i] for i in x]).bounds for _, _, t, x, _ in out])
        lo, hi = box[:, :2].min(0), box[:, 2:].max(0); pad = 0.04 * (hi - lo).max()
        for ax, (nm, m, t, x, r) in zip(axr, out):
            print(f"{case:10s} {nm:22s} {line(r)}", flush=True)
            draw(ax, m, data, t, x, r, f"{case}: {nm}")
            ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad); ax.set_aspect("equal"); ax.axis("off")
        print(f"{'':10s} bridges: {len(mp.bridges)}, landmasses: {len(mp.members)}")
    plt.tight_layout()
    plt.savefig(HERE / ("fig2_dev.png" if "states" in cases else "fig2_unseen.png"), dpi=85)
