import importlib.util, sys, numpy as np
S = sys.argv[1]
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
old, new = load(S + "/simulator_orig.py", "old"), load("src/carto_flow/symbol_cartogram/layouts/packing/_simulator.py", "new")
rng = np.random.default_rng(1)
same = []
for shape in ("circle", "square"):
    for n in (20, 150):
        P, r = rng.uniform(0, 100, (n, 2)), rng.uniform(1, 6, n)
        A = (np.abs(P[:, None] - P[None]).sum(2) < 20).astype(float); np.fill_diagonal(A, 0)
        kw = dict(positions=P, radii=r, adjacency=A, compactness=0.3, origin_weight=0.2, topology_weight=1.0, neighbor_weight=1.0, shape=shape,
                  group_ids=np.arange(n) % 3, group_weight=0.3, expansion=1.0, expansion_max_iterations=200)
        a = old.TopologyPreservingSimulator(**kw).run(max_iterations=200, show_progress=False)[0]
        b = new.TopologyPreservingSimulator(**kw).run(max_iterations=200, show_progress=False)[0]
        same.append(np.array_equal(a, b))
print("flat results identical:", same)
