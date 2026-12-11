import numpy as np
from carto_flow.symbol_cartogram.layouts.packing._simulator import TopologyPreservingSimulator as T
rng = np.random.default_rng(0)
for n in (200, 500):
    P = rng.standard_normal((n, 3)); P /= np.linalg.norm(P, axis=1)[:, None]
    r = np.sqrt(4 * 0.25 / n) * rng.uniform(0.5, 1.5, n)
    flat = np.column_stack([np.arctan2(P[:, 1], P[:, 0]), P[:, 2] * 2])
    for name, pos in (("flat", flat), ("sphere", P)):
        A = (np.linalg.norm(pos[:, None] - pos[None], axis=2) < 3 * r.mean()).astype(float); np.fill_diagonal(A, 0)
        s = T(positions=pos, radii=r, adjacency=A, compactness=0, origin_weight=0.1, topology_weight=1, neighbor_weight=1, expansion_max_iterations=500)
        out, info, _ = s.run(max_iterations=100, show_progress=False)
        i, j = np.triu_indices(n, 1)
        d = np.linalg.norm(out[i] - out[j], axis=1)
        if name == "sphere": d = 2 * np.arcsin(np.clip(d / 2, 0, 1))
        need = r[i] + r[j] + 0.05 * r.mean()
        short = need - d
        print(f"n={n} {name:6} below spacing: {(short > 0).sum():4}  largest shortfall {max(short.max(),0)/r.mean():.4f} radii; symbols touching or overlapping: {(d < r[i]+r[j]).sum()}")
