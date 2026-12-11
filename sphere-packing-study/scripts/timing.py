import time, numpy as np
from carto_flow.symbol_cartogram.layouts.packing._simulator import TopologyPreservingSimulator as T
rng = np.random.default_rng(0)
for n in (200, 500, 1000):
    P = rng.standard_normal((n, 3)); P /= np.linalg.norm(P, axis=1)[:, None]
    r = np.sqrt(4 * 0.25 / n) * rng.uniform(0.5, 1.5, n)
    flat = np.column_stack([np.arctan2(P[:, 1], P[:, 0]), P[:, 2] * 2])
    for name, pos in (("flat", flat), ("sphere", P)):
        A = (np.linalg.norm(pos[:, None] - pos[None], axis=2) < 3 * r.mean()).astype(float); np.fill_diagonal(A, 0)
        t = time.perf_counter()
        _, info, _ = T(positions=pos, radii=r, adjacency=A, compactness=0, origin_weight=0.1, topology_weight=1, neighbor_weight=1, expansion_max_iterations=500).run(max_iterations=100, show_progress=False)
        print(f"n={n:5} {name:6} {time.perf_counter()-t:6.1f}s iterations={info['iterations']} overlaps={info['final_overlaps']}", flush=True)
