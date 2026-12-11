import sys, time, warnings, numpy as np, geopandas as gpd
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from carto_flow.data import load_world
from carto_flow import plot_globe
from carto_flow.geo_utils.sphere import _unit_vectors
from carto_flow.symbol_cartogram import create_symbol_cartogram, SphereLayout, PackingLayout
import carto_flow.symbol_cartogram.layouts.sphere as sph
from carto_flow.symbol_cartogram.layouts.packing._simulator import TopologyPreservingSimulator

current = sph._place
def packing(preset):
    def place(origin, angles, adjacency, options):
        o = preset._options; a = o.advanced
        A = np.asarray(adjacency, float)
        sim = TopologyPreservingSimulator(positions=origin.copy(), radii=angles, original_positions=origin.copy(), adjacency=A,
            spacing=o.spacing, compactness=o.compactness, topology_weight=o.topology_weight, overlap_tolerance=o.overlap_tolerance,
            expansion_max_iterations=a.expansion_max_iterations, expansion=o.expansion, topology_gate_distance=a.topology_gate_distance,
            neighbor_weight=o.neighbor_weight, origin_weight=o.origin_weight, force_mode=o.force_mode.value,
            contact_tolerance=a.contact_tolerance, contact_iterations=a.contact_iterations, max_step=o.max_step,
            contact_transfer_ratio=o.contact_transfer_ratio, overlap_projection_iters=a.overlap_projection_iters,
            step_smoothing_window=a.step_smoothing_window, convergence_window=a.convergence_window)
        pos, info, _ = sim.run(max_iterations=o.max_iterations, tolerance=o.convergence_tolerance, show_progress=False)
        return pos, info["iterations"], info["final_overlaps"]
    return place

def bearing(a, b):
    z = np.array([0, 0, 1.0]); e = np.cross(z, a); e /= np.linalg.norm(e, axis=1)[:, None]; n = np.cross(a, e)
    return np.arctan2(np.sum(b * n, 1), np.sum(b * e, 1))
def arc(a, b): return np.arccos(np.clip(np.sum(a * b, -1), -1, 1))

def metrics(res):
    lr = res.layout_result; g = res.to_geodataframe()
    P = _unit_vectors(g._symbol_x.to_numpy(), g._symbol_y.to_numpy()); O = _unit_vectors(lr.positions[:, 0], lr.positions[:, 1])
    r = np.arccos(1 - np.asarray(lr.sizes) ** 2 / (2 * 6371007.18 ** 2))
    i, j = np.triu_indices(len(r), 1); gap = arc(P[i], P[j]) - r[i] - r[j]; mr = np.minimum(r[i], r[j])
    adj = (np.asarray(lr.adjacency)[i, j] > 0)
    d = bearing(P[i[adj]], P[j[adj]]) - bearing(O[i[adj]], O[j[adj]]); err = np.abs(np.degrees(np.angle(np.exp(1j * d))))
    return dict(overlaps=int((gap < -0.02 * mr).sum()), disp_med=np.degrees(np.median(arc(P, O))), disp_max=np.degrees(arc(P, O).max()),
                touching=float((gap[adj] < 0.25 * mr[adj] + 0.05 * (r[i] + r[j])[adj]).mean()), dir_med=float(np.median(err)), dir_90=float(np.percentile(err, 90)))

world = load_world()
runs = [("#255 sphere layout", current), ("packing, default", packing(PackingLayout())),
        ("packing, geographic", packing(PackingLayout.geographic())), ("packing, no compactness", packing(PackingLayout(compactness=0)))]
results = []
for name, place in runs:
    sph._place = place
    t = time.perf_counter(); res = create_symbol_cartogram(world, "pop_est", layout=SphereLayout(), show_progress=False); dt = time.perf_counter() - t
    m = metrics(res); results.append((name, res))
    print(f"{name:26} n={len(world)} t={dt:.1f}s " + " ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in m.items()), flush=True)

views = [(20, 20), (100, 30), (-80, 10)]
fig, axes = plt.subplots(len(results), 3, figsize=(15, 5 * len(results)))
for row, (name, res) in zip(axes, results):
    for ax, v in zip(row, views):
        base = plot_globe(world, "#dddddd", ax=ax, view=v)
        plot_globe(res, "pop_est", ax=base.ax, view=v); ax.set_title(f"{name}  view {v}")
fig.tight_layout(); fig.savefig(sys.argv[1] + "/sphere_packing.png", dpi=70)
