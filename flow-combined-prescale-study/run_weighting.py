"""The fit weighted per vertex against weighted by coast length, and how much extra vertices move each result.

    uv run python run_weighting.py world|us grid

"dense" adds vertices every 10 km to the edges on one side of a meridian (0 degrees on the world, 100 W on the US): the
shapes are the same, only the number of vertices differs.
"""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
from shapely.geometry import MultiPolygon, Polygon
import run_sphere_outline as so
from run_fields import scaling_run
from run_country import shape
from carto_flow.flow_cartogram.sphere import from_plane, lonlat_to_plane

warnings.simplefilter("ignore")
R = 6371.0088


def densify(g, west_of):
    def ring(c):
        out = []
        for a, b in zip(c[:-1], c[1:]):
            n = int(np.ceil(np.linalg.norm(b - a) / 10e3)) if (a[0] + b[0]) / 2 < west_of else 1
            out.extend(a + (b - a) * k / max(n, 1) for k in range(max(n, 1)))
        return np.array([*out, c[-1]])
    parts = [Polygon(ring(np.array(p.exterior.coords)), [ring(np.array(h.coords)) for h in p.interiors]) for p in shapely.get_parts(g)]
    return parts[0] if len(parts) == 1 else MultiPolygon(parts)


def centers(geometries):  # unit vector of each region's largest polygon
    out = []
    for g in geometries:
        p = max(shapely.get_parts(g), key=lambda x: x.area)
        lo, la = np.radians(np.array(p.representative_point().coords[0]))
        out.append([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    return np.array(out)


if __name__ == "__main__":
    which, grid = sys.argv[1], int(sys.argv[2])
    names, geometries, values = so.load(which)
    cut = 0.0 if which == "world" else float(lonlat_to_plane(np.array([[-100.0, 40.0]]))[0, 0])
    dense = [densify(g, cut) for g in geometries]
    print(which, "vertices", len(shapely.get_coordinates(np.array(geometries, dtype=object))), "dense",
          len(shapely.get_coordinates(np.array(dense, dtype=object))), flush=True)
    before = list(from_plane(geometries))
    results = {}
    for weighting in ("vertex", "coast"):
        for label, gg in (("as is", geometries), ("dense", dense)):
            try:
                cart, _, info = scaling_run(gg, values, grid, width_rule="floor", motion="fit", weighting=weighting)
            except Exception as e:
                print(f"{which} {grid} {weighting} {label} failed: {str(e)[:100]}", flush=True)
                continue
            after = list(from_plane(list(cart.get_geometry())))
            scores = np.array([shape(a, b) for a, b in zip(before, after)])
            out = list(cart.get_geometry())
            data = dict(seconds=info["seconds"], invalid=sum(not g.is_valid for g in out),
                        overlap=float(100 * so.M.overlap(list(shapely.make_valid(np.array(out, dtype=object))))[0]),
                        status=str(cart.status).split(".")[-1].lower(), scores=scores)
            results[weighting, label] = (before, after, data)
            keys = ("Russia", "Canada", "United States of America", "Greenland", "Australia", "Japan", "Antarctica", "Alaska", "Florida", "California", "Hawaii")
            shown = {k.replace("United States of America", "US"): round(float(scores[names.index(k)]), 2) for k in keys if k in names}
            print(f"{which} {grid} {weighting:6s} {label:5s} {data['status']} invalid {data['invalid']} overlap {data['overlap']:.2f}% "
                  f"mean shape {scores.mean():.3f} {data['seconds']:.0f} s {shown}", flush=True)
    def moved(a, b):
        km = R * np.arccos(np.clip(np.einsum("ij,ij->i", centers(results[a][1]), centers(results[b][1])), -1, 1))
        d = np.abs(results[a][2]["scores"] - results[b][2]["scores"])
        return f"centers moved median {np.median(km):.0f} km, 90th percentile {np.percentile(km, 90):.0f} km, max {km.max():.0f} km; shape changed over 0.05 in {(d > 0.05).sum()} of {len(d)}"
    for w in ("vertex", "coast"):
        if (w, "dense") in results:
            print(f"{which} {grid} {w}: effect of extra vertices: {moved((w, 'as is'), (w, 'dense'))}", flush=True)
    if ("coast", "as is") in results:
        print(f"{which} {grid} coast against vertex: {moved(('vertex', 'as is'), ('coast', 'as is'))}", flush=True)
    pickle.dump(results, open(f"weighting_{which}_{grid}.pkl", "wb"))
