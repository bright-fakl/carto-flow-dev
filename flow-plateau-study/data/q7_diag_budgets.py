exec(open(S + "/diag.py").read().split('print("== multires')[0])
print("== late runs: length and status")
for v in ("current", "floor1e-5", "cap2"):
    use(v); gdf = source("states")
    for dt in (0.2, 0.4):
        r = create_flow_cartogram(gdf, "Population", options=opts("states", 256, dt, (1e-6, 1e-6), n_iter=300, stall_patience=None))
        print(v, dt, r.status.value, r.niterations, f"{err(r.get_geometry(), gdf)}%", flush=True)
print("== longer budgets")
gdf = source("districts")
for label, kw, vs in (("128 .2/.4", dict(grid=128, tol=(0.002, 0.004)), ("current", "floor1e-5", "cap1", "cap2")), ("128 default", dict(grid=128, tol=None), ("current", "cap1", "cap2"))):
    for v in vs:
        for n in (400, 2000):
            use(v); Rec.log.clear()
            r = create_flow_cartogram(gdf, "Population", options=opts("districts", kw["grid"], 0.2, kw["tol"], n_iter=n, stall_patience=None))
            h = Rec.log[0].er
            print(label, v, n, r.status.value, r.niterations, f"err {err(r.get_geometry(), gdf)}%", "max log2 at 100/200/400/end", [f"{h[min(i, len(h)-1)]:.3f}" for i in (99, 199, 399, len(h)-1)], f"frac {Rec.log[0].fr[-1]:.2g}", flush=True)
print("== multires levels")
for v in ("current", "floor1e-5"):
    for n in (300, 1000):
        use(v); wf = CartogramWorkflow(gdf, "Population", options=opts("districts", 256, 0.2, (0.002, 0.004), n_iter=n))
        wf.morph_multiresolution(min_resolution=128, levels=3)
        print(v, n, [(int(r.grid.sx), r.status.value, r.niterations) for r in wf.results[1:]], f"{err(wf.last.get_geometry(), gdf)}%", flush=True)
