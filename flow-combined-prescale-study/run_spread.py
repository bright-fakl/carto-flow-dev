"""The landmass growth factor averaged over vertices against over area, on the US (coast weighting, the single fit).

    uv run python run_spread.py grid

"dense" adds vertices every 2 km to the edges west of 100 W; shapes are unchanged.
"""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
from shapely.geometry import MultiPolygon, Polygon
import run_sphere_outline as so
from run_fields import scaling_run
from run_country import shape
from run_weighting import R, centers
from carto_flow.flow_cartogram.sphere import from_plane, lonlat_to_plane

warnings.simplefilter("ignore")


def densify(g, west_of, spacing=2e3):
    def ring(c):
        out = []
        for a, b in zip(c[:-1], c[1:]):
            n = max(int(np.ceil(np.linalg.norm(b - a) / spacing)), 1) if (a[0] + b[0]) / 2 < west_of else 1
            out.extend(a + (b - a) * k / n for k in range(n))
        return np.array([*out, c[-1]])
    parts = [Polygon(ring(np.array(p.exterior.coords)), [ring(np.array(h.coords)) for h in p.interiors]) for p in shapely.get_parts(g)]
    return parts[0] if len(parts) == 1 else MultiPolygon(parts)


grid = int(sys.argv[1])
names, geometries, values = so.load("us")
cut = float(lonlat_to_plane(np.array([[-100.0, 40.0]]))[0, 0])
dense = [densify(g, cut) for g in geometries]
print("vertices", len(shapely.get_coordinates(np.array(geometries, dtype=object))), "dense", len(shapely.get_coordinates(np.array(dense, dtype=object))), flush=True)
before = list(from_plane(geometries))
results = {}
for rule in ("vertex", "area"):
    for label, gg in (("as is", geometries), ("dense", dense)):
        cart, _, info = scaling_run(gg, values, grid, width_rule="floor", motion="fit", weighting="coast", spread_rule=rule)
        out = list(cart.get_geometry())
        after = list(from_plane(out))
        scores = np.array([shape(a, b) for a, b in zip(before, after)])
        results[rule, label] = (before, after, scores)
        shown = {k: round(float(scores[names.index(k)]), 2) for k in ("Alaska", "Florida", "Texas", "California", "Hawaii")}
        print(f"{grid} factor over {rule:6s} {label:5s} {str(cart.status).split('.')[-1].lower()} invalid {sum(not g.is_valid for g in out)} "
              f"overlap {100 * so.M.overlap(list(shapely.make_valid(np.array(out, dtype=object))))[0]:.2f}% mean shape {scores.mean():.3f} "
              f"{info['seconds']:.0f} s {shown}", flush=True)
        print("      factors of the four largest landmasses", np.round(info["spread"][:4], 3), flush=True)


def moved(a, b):
    km = R * np.arccos(np.clip(np.einsum("ij,ij->i", centers(results[a][1]), centers(results[b][1])), -1, 1))
    d = np.abs(results[a][2] - results[b][2])
    return f"centers moved median {np.median(km):.1f} km, max {km.max():.0f} km; shape changed over 0.05 in {(d > 0.05).sum()} of {len(d)}"


for rule in ("vertex", "area"):
    print(f"{grid} factor over {rule}: effect of extra vertices: {moved((rule, 'as is'), (rule, 'dense'))}", flush=True)
print(f"{grid} area against vertex: {moved(('vertex', 'as is'), ('area', 'as is'))}", flush=True)
pickle.dump(results, open(f"spread_us_{grid}.pkl", "wb"))
