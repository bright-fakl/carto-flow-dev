"""Surface tension on equal-area flow cartograms (every region the same area), next to a tile layout.

Run from the tiles worktree with PYTHONPATH=<tile-rules-prototype>:<tile-design-study>; surface_tension.py
is loaded by path because both prototype folders have a common.py.
"""
import importlib.util
import json
import pickle
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MPoly

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

HERE = Path(__file__).parent
sys.path = [str(HERE.parent / "tile-design-study")] + [p for p in sys.path if Path(p or ".").resolve() != HERE.resolve()]
import common as K  # noqa: E402  (tile-design-study)
spec = importlib.util.spec_from_file_location("surface_tension", HERE / "surface_tension.py")
ST = importlib.util.module_from_spec(spec); sys.modules["surface_tension"] = ST; spec.loader.exec_module(ST)
warnings.filterwarnings("ignore")

VARIANTS = [("fixed outline, s=0.1", "fixed", 0.1, 1.0), ("outline anchored (weight 30), s=0.1", "pull", 0.1, 30.0),
            ("outline pull (weight 1), s=0.5", "pull", 0.5, 1.0)]
NAMES = {"states": "US states", "europe": "Europe", "africa": "Africa", "s-america": "South America",
         "asia": "Asia", "ny": "New York districts"}


def coverage_of(geoms):
    """Remove overlaps between neighbors, earlier regions keep the shared part."""
    out, done = [], []
    for g in shapely.make_valid(np.asarray(geoms, dtype=object)):
        for h in done:
            if g.intersects(h) and g.intersection(h).area > 0:
                g = g.difference(h)
        g = shapely.union_all([p for p in shapely.get_parts(g) if p.geom_type in ("Polygon", "MultiPolygon")])
        out.append(g); done.append(g)
    return out


def ipq(geoms):
    g = np.asarray(geoms, dtype=object)
    return 4 * np.pi * shapely.area(g) / shapely.length(g) ** 2


def draw(ax, geoms, colors, labels, title):
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            ax.add_patch(MPoly(np.asarray(p.exterior.coords), fc=colors[i], ec="k", lw=0.4))
        c = max(shapely.get_parts(g), key=lambda p: p.area).representative_point()
        ax.text(c.x, c.y, labels[i], ha="center", va="center", fontsize=6)
    ax.autoscale_view(); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=10)


tiles = {d["key"]: d for d in json.loads((HERE.parent / "tile-editor" / "data.json").read_text())}
rows = []
for case in sys.argv[1:] or list(NAMES):
    try:
        data = K.load(case)
        geoms = coverage_of(K.R.C.unit_geometries(data))
        labels = data["labels"]
        colors = [tuple(c) if not isinstance(c, str) else c for c in K.R.C.colors(np.array([g.centroid.coords[0] for g in geoms]))]
        gdf = gpd.GeoDataFrame({"one": np.ones(len(geoms))}, geometry=geoms, crs=data["gdf"].crs)
        fc = create_flow_cartogram(gdf, "one", options=MorphOptions(show_progress=False, validity="repair-quadtree", n_iter=500))
        flow = list(fc.get_geometry())
        mesh = ST.build_mesh(flow)
        panels = [("input", geoms), ("equal-area flow cartogram", flow)]
        for title, outline, s, mu in VARIANTS:
            X, st = ST.solve(ST.Problem(mesh, np.ones(len(flow)), outline=outline), s, mu=mu)
            panels.append((title, ST.mesh_geometries(mesh, X)))
        fig, axs = plt.subplots(2, 3, figsize=(21, 13))
        axs = axs.ravel()
        for ax, (title, g) in zip(axs, panels):
            A = shapely.area(np.asarray(g, dtype=object))
            err = float(np.abs(A / A.mean() - 1).max())
            extra = "" if title == "input" else f", largest area error {err:.1%}"
            draw(ax, g, colors, labels, f"{title}\nmean compactness {ipq(g).mean():.2f}{extra}")
            rows.append(dict(map=case, panel=title, ipq_mean=round(float(ipq(g).mean()), 3), ipq_min=round(float(ipq(g).min()), 3),
                             area_err_max=None if title == "input" else round(err, 4), status=str(fc.status)))
            print(rows[-1], flush=True)
        t = tiles[case]
        lay = next(l for l in t["layouts"] if l["key"] == "raw+coast+cuts")
        ax = axs[5]
        for i, (q, r) in enumerate(lay["cells"]):
            x, y = q + r / 2, -r * np.sqrt(3) / 2
            ang = np.radians(np.arange(6) * 60 + 90)
            ax.add_patch(MPoly(np.c_[x + np.cos(ang) / np.sqrt(3), y + np.sin(ang) / np.sqrt(3)], fc=t["colors"][i], ec="k", lw=0.5))
            ax.text(x, y, t["labels"][i], ha="center", va="center", fontsize=6)
        ax.autoscale_view(); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title("tile layout for comparison: (b) original map + coast", fontsize=10)
        fig.suptitle(f"{NAMES[case]}: equal area per region", fontsize=14)
        plt.tight_layout(); plt.savefig(HERE / f"equal_{case}.png", dpi=70); plt.close(fig)
        (HERE / "data" / f"equal_{case}.pkl").write_bytes(pickle.dumps(panels))
    except Exception as e:  # report and continue with the next map
        print(case, "FAILED", type(e).__name__, e, flush=True)
(HERE / "data" / "equal_area.json").write_text(json.dumps(rows, indent=1))
