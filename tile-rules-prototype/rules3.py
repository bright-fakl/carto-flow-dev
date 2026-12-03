"""Third round: chain moves that fill holes, and an edge-and-side score that is measured only.

    uv run python rules3.py     # all eight maps, writes fig3_1.png, fig3_2.png, results3.csv

A hole is an enclosed set of unused tiles surrounded by one landmass, unless it lies at a large body of
water of the input: a part of closing(union, 0.75 tile) minus the union of at least one tile area.
"""
import csv, sys, time
import numpy as np, shapely, matplotlib.pyplot as plt
import rules2 as R
from carto_flow.symbol_cartogram.layouts.tiles import _descent as D
import carto_flow.symbol_cartogram.layouts.tiles as T_

original = D.contact_descent
def use(f):
    D.contact_descent = f
    if hasattr(T_, "contact_descent"):
        T_.contact_descent = f


class Map3(R.Map):
    def __init__(self, data, tr):
        super().__init__(data, tr)
        m = len(self.cen)
        full = max(map(len, self.nb))
        self.edge = np.array([len(x) < full for x in self.nb])
        self.S = R.csr_array(self.A.astype(np.int8))
        union = shapely.union_all(shapely.make_valid(np.asarray(self.geoms, dtype=object)))
        r = 0.75 * self.step
        water = shapely.difference(union.buffer(r).buffer(-r), union)
        tile_area = tr.polygons[0].area
        self.water = [p for p in getattr(water, "geoms", [water]) if p.area >= tile_area]
        self.at_water = np.zeros(m, bool)
        for p in self.water:
            self.at_water |= shapely.distance(shapely.points(self.cen), p) < 0.75 * self.step
        self._outward(union)

    def outside(self, T):
        """Unused tiles connected to the border of the lattice through unused tiles."""
        empty = np.ones(len(self.cen), bool); empty[T] = False
        reach = empty & self.edge
        while True:
            new = empty & ~reach & (self.S @ reach.astype(np.int32) > 0)
            if not new.any():
                return empty, reach
            reach |= new

    def holes(self, T):
        empty, reach = self.outside(T)
        left = set(np.flatnonzero(empty & ~reach).tolist())
        occ = {int(t): g for g, t in enumerate(T)}
        out = []
        while left:
            comp = [left.pop()]
            for x in comp:
                for y in self.nb[x]:
                    if int(y) in left:
                        left.remove(int(y)); comp.append(int(y))
            around = {int(self.part[occ[int(u)]]) for t in comp for u in self.nb[t] if int(u) in occ}
            if len(around) == 1 and not self.at_water[comp].any():
                out.append(comp)
        return out

    def violations(self, T):
        counts, graded = super().violations(T)
        n = sum(len(h) for h in self.holes(T))
        return counts + [n], graded + n

    def chains(self, T, depth=4):
        """Shift regions one after another into a hole until the vacated tile lies on the outside."""
        _, reach = self.outside(T)
        occ = {int(t): g for g, t in enumerate(T)}

        def walk(T2, hole, moved, d):
            for u in self.nb[hole]:
                g = occ.get(int(u))
                if g is None or g in moved:
                    continue
                T3 = T2.copy(); T3[g] = hole
                if reach[self.nb[u]].any():
                    yield T3
                if d > 1:
                    yield from walk(T3, int(u), moved | {g}, d - 1)

        for comp in self.holes(T):
            for h in comp:
                yield from walk(T, h, frozenset(), depth)

    def repair(self, T, sweeps=30):
        T = super().repair(T, sweeps)
        for _ in range(sweeps):
            best, pick = self.score(T), None
            for T2 in self.chains(T):
                if (s := self.score(T2)) < best - 1e-9:
                    best, pick = s, T2
            if pick is None:
                break
            limit = self.limit
            T = super().repair(pick, sweeps)
            self.limit = limit
        return T

    # ---- edge and side score (measured only)
    def _outward(self, union):
        """Per region: weight and direction in which its outline faces away from all other regions."""
        tol = 0.05 * self.step
        tree = shapely.STRtree(self.geoms)
        self.w = np.zeros(self.n); self.dir = np.zeros((self.n, 2))
        for i, g in enumerate(self.geoms):
            line = g.boundary
            s = (np.arange(400) + 0.5) / 400 * line.length
            pts = shapely.line_interpolate_point(line, s)
            hit = tree.query(pts, predicate="dwithin", distance=tol)
            shared = np.zeros(400, bool)
            shared[hit[0][hit[1] != i]] = True
            xy = shapely.get_coordinates(pts) - np.array(g.centroid.coords[0])
            unit = xy / np.maximum(np.linalg.norm(xy, axis=1)[:, None], 1e-12)
            v = (unit * ~shared[:, None]).mean(0)
            self.w[i] = np.linalg.norm(v); self.dir[i] = v / max(self.w[i], 1e-12)

    def edge_error(self, T):
        """Per region 0 (faces outward on its true side) to 1 (buried inside, or facing the opposite way)."""
        _, reach = self.outside(T)
        full = max(map(len, self.nb))
        err = np.ones(self.n)
        for g in range(self.n):
            t = T[g]
            free = [u for u in self.nb[t] if reach[u]]
            if not free and len(self.nb[t]) == full:
                continue
            v = (self.cen[free] - self.cen[t]).sum(0) if free else np.zeros(2)
            norm = np.linalg.norm(v)
            err[g] = 0.5 if norm < 1e-6 * self.step else (1 - v @ self.dir[g] / norm) / 2
        return err

    def edge_score(self, T):
        return float((self.w * self.edge_error(T)).sum() / self.w.sum())


def run(case):
    data = R.load(case)
    base = []
    for lay, f in ((R.TileLayout(), original), (R.TileLayout(), lambda tile_of, *a, **k: tile_of.copy()),
                   (R.GridBasedLayout(tiling="hexagon"), original)):
        use(f)
        lr = R.create_symbol_cartogram(data["gdf"], layout=lay, show_progress=False).layout_result
        base.append((Map3(data, lr.tiling_result), R.Map(data, lr.tiling_result), lr.tiling_result, R.tiles_of(lr, len(R.C.unit_geometries(data)))))
    use(original)
    m3, m2, tr, start = base[1]
    previous = m2.repair(start)
    t0 = time.perf_counter(); filled = m3.repair(start); dt = time.perf_counter() - t0
    shown = [("tiles layout today", base[0][0], base[0][2], base[0][3]), ("new search, last round", m3, tr, previous),
             ("new search + hole filling", m3, tr, filled), ("grid layout", base[2][0], base[2][2], base[2][3])]
    rows = []
    for name, mp, t, T in shown:
        r = R.report(mp, T)
        v = mp.violations(T)[0]
        rows.append(dict(case=case, layout=name, broken=sum(v[:4]), hole_tiles=v[4], touch=round(r["touch"], 3), false=r["false"],
                         edge=round(mp.edge_score(T), 3), disp=round(r["disp"], 2), water_bodies=len(mp.water),
                         seconds=round(dt, 1) if "filling" in name else ""))
        print(rows[-1], flush=True)
    return data, shown, rows


NAMES = {"states": "US states", "europe": "Europe", "asia": "Asia", "africa": "Africa", "s-america": "South America",
         "n-america": "North America", "ny": "New York districts", "ca": "California districts"}

if __name__ == "__main__":
    allrows = []
    for fname, cases in (("fig3_1.png", ["europe", "states", "ny", "ca"]), ("fig3_2.png", ["asia", "africa", "s-america", "n-america"])):
        fig, axes = plt.subplots(len(cases), 4, figsize=(28, 7.5 * len(cases)))
        for axr, case in zip(axes, cases):
            data, shown, rows = run(case); allrows += rows
            box = np.array([shapely.union_all([t.polygons[i] for i in x]).bounds for _, _, t, x in shown])
            lo, hi = box[:, :2].min(0), box[:, 2:].max(0); pad = 0.04 * (hi - lo).max()
            for ax, (name, mp, t, T), row in zip(axr, shown, rows):
                r = R.report(mp, T)
                R.C.draw(ax, r["u"], t, mp.geoms, data["labels"], "", 8)
                for p in mp.water:
                    for q in getattr(p, "geoms", [p]):
                        ax.fill(*q.exterior.xy, color="#bcdcf5", zorder=0.5, alpha=0.6)
                for comp in mp.holes(T):
                    for h in comp:
                        ax.plot(*t.polygons[h].exterior.xy, color="red", lw=2.5, ls="--", zorder=6)
                ax.set_title(f"{NAMES[case]}: {name}\n{row['broken']} broken rules, {row['hole_tiles']} hole tiles\n"
                             f"{row['touch']:.0%} touching, {row['false']} false, edge and side error {row['edge']:.2f}", fontsize=13)
                ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad); ax.set_aspect("equal"); ax.axis("off")
        plt.tight_layout(h_pad=3); plt.savefig(R.HERE / fname, dpi=70); plt.close()
    with open(R.HERE / "results3.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0])); w.writeheader(); w.writerows(allrows)
    # the region the user named
    for case, lab in (("states", "FL"), ("asia", "CHI")):
        data, shown, _ = run(case)
        for name, mp, t, T in shown:
            g = data["labels"].index(lab)
            print(case, lab, name, "weight", round(mp.w[g], 2), "dir", np.round(mp.dir[g], 2), "error", round(mp.edge_error(T)[g], 2))
