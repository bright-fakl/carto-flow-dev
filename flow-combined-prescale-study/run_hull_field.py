"""How close is the velocity field from an outline to a scaling of Alaska, and what does a disk outline give?

A linear field v = A x + t is fitted to the initial velocity on Alaska's land cells. A scaling has A = -k I and no
residual. Then the US morph is run with each outline. Writes outline_disk.png.
"""
import sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib.pyplot as plt
import geopandas as gpd
from scipy.ndimage import gaussian_filter
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
import bench as b
from run_comb_lib import shapes
from run_hull import hull_field, run
from run_outline import original

warnings.simplefilter("ignore")
exec(open("run_hull_buffer.py").read().split('warnings.simplefilter("ignore")\n')[1].split("variants = [")[0])


def disk(hulls):
    hulls = hulls.copy()
    hulls[ak] = shapely.minimum_bounding_circle(hulls[ak])
    return hulls


def smoothed(field, sigma):
    def wrapped(geoms, values, grid, target, **kwargs):
        rho, mask = field(geoms, values, grid, target, **kwargs)
        return gaussian_filter(rho, (sigma / grid.dy, sigma / grid.dx)), mask

    return wrapped


variants = [("no outline", original), ("hull", hull_field("land")), ("hull + 600 km", hull_field("land", None, buffered(600e3))),
            ("disk", hull_field("land", None, disk)), ("disk, smoothed 100 km", smoothed(hull_field("land", None, disk), 100e3))]
results = []
for name, field in variants:
    record = []

    def spy(geoms, values, grid, target, **kwargs):
        rho, mask = field(geoms, values, grid, target, **kwargs)
        if not record:
            record.append((rho.copy(), mask.copy(), grid))
        return rho, mask

    out, cart, err = run(C, spy, 512)
    rho, mask, grid = record[0]
    vx, vy = VelocityComputerFFTW(grid).compute(rho)[:2]
    cells = mask == ak
    X = np.column_stack([grid.X[cells] - grid.X[cells].mean(), grid.Y[cells] - grid.Y[cells].mean(), np.ones(cells.sum())])
    v = np.column_stack([vx[cells], vy[cells]])
    fit = np.linalg.lstsq(X, v, rcond=None)[0]
    A = fit[:2].T
    rates = np.linalg.eigvalsh((A + A.T) / 2)  # both negative: contraction along the two principal axes
    moving = v - v.mean(axis=0)
    residual = np.sqrt(((X @ fit - v) ** 2).sum() / (moving ** 2).sum())
    status = str(cart.status).split(".")[-1].lower()
    sh = shapes(C, out)
    print(f"{name:22s} axis ratio of contraction {rates.max() / rates.min():5.2f}  non-linear part {residual:.0%}  | {status:9s} mean {err.mean_error_pct:.3g} "
          f"Alaska {sh.get('Alaska')} length {length(out[ak]):.1f} contiguous {sh.get('contiguous U')}", flush=True)
    results.append((name, out, status, sh.get("Alaska"), length(out[ak])))

fig, axes = plt.subplots(2, 5, figsize=(25, 9), constrained_layout=True)
for col, (name, out, status, score, size) in enumerate(results):
    gpd.GeoSeries(out).plot(ax=axes[0, col], color=[plt.cm.tab20(i % 20) for i in range(len(out))], edgecolor="black", linewidth=0.3)
    axes[0, col].set_title(f"{name}\n{status}")
    gpd.GeoSeries([out[ak]]).plot(ax=axes[1, col], color="#4878a8", edgecolor="black", linewidth=0.6)
    axes[1, col].set_title(f"Alaska {score}, arm length {size:.1f}")
for ax in axes.flat:
    ax.set_aspect("equal"); ax.axis("off")
fig.savefig("outline_disk.png", dpi=70)
