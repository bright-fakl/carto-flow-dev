"""The single fit with and without a scaling per region (gsphere country=500e3), width floor, sphere mode.

    uv run python run_country.py world|us grid

Shape scores are of each region's largest polygon (1 = unchanged). "cape" is how far east of 180 degrees Russia reaches.
"""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M
import run_sphere_outline as so
from run_fields import scaling_run
from run_motion import arcs
import gsphere
from carto_flow.flow_cartogram.sphere import from_plane

warnings.simplefilter("ignore")
VARIANTS = {"one fit": dict(motion="fit"), "one fit + country scaling": dict(motion="fit", country=500e3)}


def mainland(g):
    return max(shapely.get_parts(g), key=lambda p: p.area)


def shape(a, b):
    a, b = so.local(mainland(a)), so.local(mainland(b))
    return float(M.iou_similarity(M.normalize(a), M.normalize(b))) if b.area > 0 else 0.0


if __name__ == "__main__":
    which, grid = sys.argv[1], int(sys.argv[2])
    names, geometries, values = so.load(which)
    before = list(from_plane(geometries))
    results = {}
    for label, kw in VARIANTS.items():
        try:
            cart, inp, info = scaling_run(geometries, values, grid, width_rule="floor", **kw)
        except Exception as e:
            print(f"{which} {grid} {label:26s} failed: {str(e)[:100]}", flush=True)
            continue
        out = list(cart.get_geometry())
        after = list(from_plane(out))
        groups = gsphere._components(inp, len(inp))
        d0, d1 = arcs(inp, groups), arcs(out, groups)
        near = [p for p, d in d0.items() if 30 < d < 500]
        scores = np.array([shape(a, b) for a, b in zip(before, after)])
        shown = {k: round(float(scores[names.index(k)]), 2) for k in
                 (("Russia", "Canada", "United States of America", "China", "Brazil", "India", "Greenland", "Australia", "Japan", "Antarctica")
                  if which == "world" else ("Alaska", "Florida", "Texas", "California", "Michigan", "Hawaii")) if k in names}
        err = cart.get_errors()
        data = dict(seconds=info["seconds"], invalid=sum(not g.is_valid for g in out), status=str(cart.status).split(".")[-1].lower(),
                    overlap=float(100 * so.M.overlap(list(shapely.make_valid(np.array(out, dtype=object))))[0]),
                    closed=f"{sum(d1.get(p, 0) < 30 for p in near)}/{len(near)}", shown=shown, mean=round(float(scores.mean()), 3), scores=scores)
        if which == "world":
            x = shapely.get_coordinates(after[names.index("Russia")])[:, 0]
            data["cape"] = round(float((x[x < -90] + 180).max())) if (x < -90).any() else 0
        results[label] = (before, after, data)
        print(f"{which} {grid} {label:26s} {data['status']} max {err.max_error_pct:.3g}% invalid {data['invalid']} overlap {data['overlap']:.2f}% "
              f"closed {data['closed']} cape {data.get('cape', '-')} mean shape {data['mean']} {data['seconds']:.0f} s {shown}", flush=True)
    if len(results) == 2:
        a, b = (results[k][2]["scores"] for k in VARIANTS)
        print(f"{which} {grid} regions better by 0.05: {(b - a > 0.05).sum()}, worse by 0.05: {(a - b > 0.05).sum()} of {len(a)}", flush=True)
    pickle.dump(results, open(f"country_{which}_{grid}.pkl", "wb"))
