"""Figures of the report: globe views of the poles and a world view per test case and method; solver accuracy."""
import json
import pickle
import sys
import warnings

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from spherelib import R, region_to_plane, wrap_plane

warnings.filterwarnings("ignore")
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
LONLAT = f"+proj=longlat +R={R} +no_defs"
VIEWS = {
    "north": f"+proj=ortho +lat_0=90 +lon_0=0 +R={R}",
    "south": f"+proj=ortho +lat_0=-90 +lon_0=0 +R={R}",
    "world": f"+proj=eqearth +R={R}",
}
LABEL = {"input": "input", "M0": "M0 (PR 248)", "M0fix": "M0fix",
         "M1": "(a) M1 moved poles", "M2": "(b) M2 lat-lon, on sphere"}


def borders(regions):
    """True borders as longitude/latitude lines (no seams, no pole edges), split at the antimeridian."""
    lines = []
    for reg in regions:
        for poly in reg:
            for r in poly:
                r = np.vstack([r, r[:1]])
                from spherelib import slerp_densify
                r = slerp_densify(r[:-1], 1.0)
                r = np.vstack([r, r[:1]])
                lon = np.degrees(np.arctan2(r[:, 1], r[:, 0]))
                lat = np.degrees(np.arcsin(np.clip(r[:, 2], -1, 1)))
                cut = np.nonzero(np.abs(np.diff(lon)) > 180)[0] + 1
                for seg_lon, seg_lat in zip(np.split(lon, cut), np.split(lat, cut)):
                    if len(seg_lon) > 1:
                        lines.append(shapely.LineString(np.column_stack([seg_lon, seg_lat])))
    return gpd.GeoSeries(lines, crs=LONLAT)


def to_lonlat(reg):
    g = region_to_plane(reg)
    g = wrap_plane(g if g.is_valid else shapely.make_valid(g))
    g = shapely.segmentize(g, R * np.radians(1.0))
    return shapely.transform(g, lambda c: np.column_stack([np.degrees(c[:, 0] / R),
                                                           np.degrees(np.arcsin(np.clip(c[:, 1] / R, -1, 1)))]))


def frame(regions, color):
    return gpd.GeoDataFrame({"c": color}, geometry=[to_lonlat(r) for r in regions], crs=LONLAT)


def draw(ax, gdf, view, lines=None):
    if view != "world":
        clip = shapely.box(-180, 0, 180, 90) if view == "north" else shapely.box(-180, -90, 180, 0)
        gdf = gdf.copy()
        gdf["geometry"] = gdf.geometry.make_valid().intersection(clip)
        gdf = gdf[~gdf.geometry.is_empty]
        ax.add_patch(plt.Circle((0, 0), R, color="#e8eef4", zorder=0))
        ax.set_xlim(-R * 1.02, R * 1.02)
        ax.set_ylim(-R * 1.02, R * 1.02)
    g = gdf.to_crs(VIEWS[view])
    g.plot(column="c", cmap="RdBu_r", vmin=-1, vmax=1, ax=ax, edgecolor="none")
    if lines is not None:
        if view != "world":
            lines = lines.intersection(clip)
            lines = lines[~lines.is_empty]
        lines.to_crs(VIEWS[view]).plot(ax=ax, color="k", linewidth=0.25)
    ax.set_axis_off()
    ax.set_aspect("equal")


def case_figure(case, grid=256, methods=("M0", "M1", "M2"), suffix=""):
    d = pickle.load(open(f"{OUT}/{case}{suffix}_g{grid}.pkl", "rb"))
    rows = [("input", d["regs"], np.zeros(len(d["regs"])))]
    for m in methods:
        if m in d["res"]:
            ev = d["res"][m]["ev"]
            rows.append((m, d["res"][m]["out"], np.log2(np.maximum(ev["a_out"], 1) / ev["target"])))
    fig, axes = plt.subplots(len(rows), 3, figsize=(13, 3.6 * len(rows)), gridspec_kw=dict(width_ratios=[1, 1, 2]))
    for (m, regs, col), ax in zip(rows, axes):
        gdf = frame(regs, np.clip(col, -1, 1))
        lines = borders(regs)
        for a, view in zip(ax, ("north", "south", "world")):
            draw(a, gdf, view, lines)
        ax[0].set_title(f"{LABEL[m]}: north pole", fontsize=9, loc="left")
        ax[1].set_title("south pole", fontsize=9, loc="left")
        ax[2].set_title("world (Equal Earth)", fontsize=9, loc="left")
    sm = plt.cm.ScalarMappable(cmap="RdBu_r", norm=plt.Normalize(-1, 1))
    cb = fig.colorbar(sm, ax=axes, shrink=0.4, location="bottom", pad=0.02)
    cb.set_label("log2(area / target); blue too small, red too large")
    fig.savefig(f"{OUT}/fig_{case}{suffix}.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def rotation_figure(case, grid=256, methods=("M0", "M1", "M2"), view="south"):
    d = pickle.load(open(f"{OUT}/{case}_g{grid}.pkl", "rb"))
    fig, axes = plt.subplots(1, len(methods), figsize=(4.3 * len(methods), 4.5))
    for ax, m in zip(np.atleast_1d(axes), methods):
        r = d["res"][m]
        for regs, color in ((r["out"], "k"), (r["out_rot"], "#d62728")):
            clip = shapely.box(-180, -90, 180, 0) if view == "south" else shapely.box(-180, 0, 180, 90)
            g = borders(regs).intersection(clip)
            g[~g.is_empty].to_crs(VIEWS[view]).plot(ax=ax, color=color, linewidth=0.6)
        ax.add_patch(plt.Circle((0, 0), R, color="#e8eef4", zorder=0))
        ax.set_xlim(-R * 1.02, R * 1.02)
        ax.set_ylim(-R * 1.02, R * 1.02)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(f"{LABEL[m]}\nborder shift median {np.median(r['shift_mean']):.0f} km, max {r['shift_max'].max():.0f} km", fontsize=9)
    fig.suptitle(f"{case}, {view} pole: black = input as given, red = input rotated, result rotated back", fontsize=10)
    fig.savefig(f"{OUT}/fig_rotation_{case}.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def solver_figure():
    rows = json.load(open(f"{OUT}/solver_accuracy.json"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, l in zip(axes, (1, 5)):
        sel = [r for r in rows if r[1] == l]
        g = [r[0] for r in sel]
        for key, lab, st in (("cea", "CEA grid, current", "o-"), ("cea_fix", "CEA grid, pole-row fix", "s-"),
                             ("ll", "lat-lon grid (M2)", "^-")):
            ax.plot(g, [100 * r[2][key][0] for r in sel], st, label=f"{lab}: cells above 75 deg")
        ax.plot(g, [100 * r[2]["cea_pole"] for r in sel], "k:", label="vertex on a pole line (CEA; cannot move)")
        ax.plot(g, [100 * r[2]["ll_pole"] for r in sel], "g--", label="vertex at a pole (M2, interpolated)")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(g, [str(x) for x in g])
        ax.set_xlabel("cells around the equator")
        ax.set_ylabel("max velocity error, % of max speed")
        ax.set_title(f"degree {l} harmonic, tilted axis" if l > 1 else "degree 1 harmonic (x), pole moves", fontsize=9)
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=7)
    fig.savefig(f"{OUT}/fig_solver.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    solver_figure()
    for c in ("T1", "T2", "T3", "T0"):
        case_figure(c)
    case_figure("T1", suffix="long")
    rotation_figure("T1", view="south")
    rotation_figure("T3", view="south")
