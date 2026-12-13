"""Push and riding along against one fit of the groups' motions (gsphere motion="fit"), on the sphere.

    uv run python run_motion.py world|us grid [variant ...]

"closed" counts pairs of landmasses 30 to 500 km apart at the start that end less than 30 km apart.
"""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
import gsphere
from carto_flow.flow_cartogram.sphere import RADIUS as R, from_plane
from carto_flow.flow_cartogram.sphere_rings import _unit
import run_sphere_outline as so
from run_conformal import equal_earth
from run_fields import scaling_run

warnings.simplefilter("ignore")
VARIANTS = {"push and riding along": {}, "one fit": dict(motion="fit"), "one fit, reach 500 km": dict(motion="fit", fit_reach=500e3),
            "neither": dict(push=False, follow=None)}


def arcs(geometries, groups):
    P = [_unit(shapely.get_coordinates(np.array(geometries, dtype=object)[idx])) for idx in groups]
    T = [cKDTree(p) for p in P]
    return {(i, j): 2 * R * np.arcsin(min(T[i].query(P[j])[0].min(), 2) / 2) / 1000
            for i in range(len(P)) for j in range(i + 1, len(P)) if len(P[i]) and len(P[j])}


if __name__ == "__main__":
    which, grid = sys.argv[1], int(sys.argv[2])
    names, geometries, values = so.load(which)
    before = list(from_plane(geometries))
    try:
        results = pickle.load(open(f"motion_{which}_{grid}.pkl", "rb"))
    except FileNotFoundError:
        results = {}
    for label, kw in list(VARIANTS.items()):  # the same motions with the blend width of the planned design
        VARIANTS[label + ", region width"] = dict(kw, width_rule="region")
        VARIANTS[label + ", width floor"] = dict(kw, width_rule="floor")
    for label in sys.argv[3:] or list(VARIANTS)[:4]:
        try:
            cart, inp, info = scaling_run(geometries, values, grid, **VARIANTS[label])
        except Exception as e:
            print(f"{which} {grid} {label:24s} failed: {type(e).__name__}: {str(e)[:100]}", flush=True)
            continue
        out = list(cart.get_geometry())
        err = cart.get_errors()
        after = list(from_plane(out))
        groups = gsphere._components(inp, len(inp))
        d0, d1 = arcs(inp, groups), arcs(out, groups)
        near = [p for p, d in d0.items() if 30 < d < 500]
        data = dict(status=str(cart.status).split(".")[-1].lower(), it=int(cart.last.iteration), max=float(err.max_error_pct),
                    seconds=info["seconds"], field=info["field_seconds"], invalid=sum(not g.is_valid for g in out),
                    overlap=float(100 * so.M.overlap(list(shapely.make_valid(np.array(out, dtype=object))))[0]),
                    closed=f"{sum(d1.get(p, 0) < 30 for p in near)}/{len(near)}", shapes=so.score(names, before, after, which))
        results[label] = (before, after, data)
        print(f"{which} {grid} {label:24s} {data['status']:10s} it {data['it']:4d} max {data['max']:.3g}% invalid {data['invalid']:2d} "
              f"overlap {data['overlap']:.2f}% closed {data['closed']} {data['seconds']:5.1f} s (field {data['field']:.1f}) {data['shapes']}", flush=True)
        pickle.dump(results, open(f"motion_{which}_{grid}.pkl", "wb"))

    order = [v for v in VARIANTS if v in results]
    fig, axes = plt.subplots(2, 2, figsize=(20, 12 if which == "world" else 13), constrained_layout=True)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, label in zip(axes.ravel(), order):
        _, after, data = results[label]
        for i, g in enumerate(after):
            for part in shapely.get_parts(shapely.transform(g, equal_earth)):
                if part.geom_type == "Polygon":
                    ax.fill(*part.exterior.xy, facecolor=plt.get_cmap("tab20")(i % 20), edgecolor="black", linewidth=0.25)
        items = list(data["shapes"].items())
        ax.set_title(f"{label}: {data['status']}, {data['seconds']:.0f} s, overlap {data['overlap']:.1f}%, closed {data['closed']}\n"
                     + ", ".join(f"{k} {v}" for k, v in items), fontsize=10)
        ax.set_aspect("equal")
        if which == "us":
            c = equal_earth(np.array([[-180, 10], [-50, 10], [-180, 75], [-50, 75]]))
            ax.set_xlim(c[:, 0].min(), c[:, 0].max()); ax.set_ylim(c[:, 1].min(), c[:, 1].max())
    fig.savefig(f"motion_{which}_{grid}.png", dpi=80)
