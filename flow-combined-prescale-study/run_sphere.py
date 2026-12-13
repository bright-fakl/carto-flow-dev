"""World map on the sphere. Arguments: source (off, full, log) [n_iter]. Run with the main branch on PYTHONPATH."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, pyproj
from scipy.spatial import cKDTree
import carto_flow, gsphere, make_figures as M
from carto_flow.data import load_world
from carto_flow.flow_cartogram.sphere import RADIUS as R, from_plane, to_plane
from carto_flow.flow_cartogram.sphere_rings import _unit

source = sys.argv[1]
grid = next((int(a[4:]) for a in sys.argv[2:] if a.startswith("grid")), 1024)
by_polygon = "poly" in sys.argv[2:]
strength = next((float(a[8:]) for a in sys.argv[2:] if a.startswith("strength")), 1.0)
keep = "keep" in sys.argv[2:]
follow = next((float(a[6:]) * 1e3 for a in sys.argv[2:] if a.startswith("follow")), None)  # followNNNN: reach in km
df = load_world()
names = list(df["name"].values)
plane = to_plane(df)
cart, inp, info = gsphere.morph(list(plane.geometry.values), df["pop_est"].values.astype(float), source=source, grid=grid,
                                n_iter=2000, strength=strength, by_polygon=by_polygon, shape_keeping=keep, follow=follow)
out = list(cart.get_geometry())
before, after = from_plane(inp), from_plane(out)


def local(g):  # in an equal-area projection centered on the shape, so that the shape is judged without the map's distortion
    g = shapely.make_valid(g)
    pts = shapely.get_coordinates(g)
    lo, la = np.radians(pts[:, 0]), np.radians(pts[:, 1])
    m = np.array([np.mean(np.cos(la) * np.cos(lo)), np.mean(np.cos(la) * np.sin(lo)), np.mean(np.sin(la))])
    crs = f"+proj=laea +lon_0={np.degrees(np.arctan2(m[1], m[0]))} +lat_0={np.degrees(np.arctan2(m[2], np.hypot(m[0], m[1])))} +R={R} +units=m"
    t = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    x = shapely.make_valid(shapely.transform(g, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1]))))
    return shapely.union_all([p for p in shapely.get_parts(x) if p.geom_type in ("Polygon", "MultiPolygon")])


shape = {}
for n in ("Antarctica", "Greenland", "Australia", "Russia", "Canada", "Japan", "Taiwan", "South Africa", "Argentina", "India"):
    a, b = local(before[names.index(n)]), local(after[names.index(n)])
    shape[n[:6]] = round(float(M.iou_similarity(M.normalize(a), M.normalize(b))), 2) if b.area > 0 else 0
groups = gsphere._components(inp, len(inp))
big = max(range(len(groups)), key=lambda k: len(groups[k]))


def arcs(geoms):  # great-circle distance between groups, along their vertices
    P = [_unit(shapely.get_coordinates(np.array(geoms, dtype=object)[idx])) for idx in groups]
    T = [cKDTree(p) for p in P]
    return {(i, j): 2 * R * np.arcsin(min(T[i].query(P[j])[0].min(), 2) / 2) / 1000 for i in range(len(P)) for j in range(i + 1, len(P))}


d0, d1 = arcs(inp), arcs(out)
near = [p for p, d in d0.items() if 30 < d < 500]
gap = {n: d1[tuple(sorted((big, k)))] for n in ("Japan", "Taiwan") for k in [next(k for k, idx in enumerate(groups) if names.index(n) in idx)] if k != big}
err = cart.get_errors()
print(f"{source:5s} {str(cart.status).split('.')[-1]} it {cart.last.iteration} max {err.max_error_pct:.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
      f"invalid {sum(not x.is_valid for x in out)} touching {sum(d1[p] < 30 for p in near)}/{len(near)} " + " ".join(f"{k} gap {v:.0f} km (input {d0[tuple(sorted((big, next(i for i, idx in enumerate(groups) if names.index(k) in idx))))]:.0f})" for k, v in gap.items()))
print(f"{source:5s} shapes {shape}")
print(f"{source:5s} seconds {info['seconds']:.0f}, scaling field {info['field_seconds']:.0f}; groups {len(info['groups'])}, largest {info['groups'][0]} regions, farthest point {info.get('angle')} degrees from its center", flush=True)
pickle.dump((list(before), list(after)), open(f"sphere_{source}{'_poly' if by_polygon else ''}{'_keep' if keep else ''}{f'_follow{follow / 1e3:.0f}' if follow else ''}{f'_strength{strength:g}' if strength != 1 else ''}{f'_grid{grid}' if grid != 1024 else ''}.pkl", "wb"))
