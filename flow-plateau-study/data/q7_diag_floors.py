exec(open(S + "/diag.py").read().split('print("== multires')[0])
for lab, fl in (("1/8", 0.125), ("1/16", 1/16), ("1/32", 1/32), ("1/64", 1/64), ("1e-3", 1e-3), ("1e-5", 1e-5)):
    VARIANTS[lab] = (fl, None); use(lab)
    a = multires("districts", (0.002, 0.004))
    wf_n = []
    gdf = source("districts"); wf = CartogramWorkflow(gdf, "Population", options=opts("districts", 256, 0.2, (0.002, 0.004), n_iter=1000)); wf.morph_multiresolution(min_resolution=128, levels=3)
    long = (sum(r.niterations for r in wf.results[1:]), wf.last.status.value[:4], err(wf.last.get_geometry(), gdf))
    b = single("states", 256, 0.2, (1e-6, 1e-6), n_iter=1500)
    c = single("states", 256, 0.2, (1e-4, 1e-3))
    d = single("districts", 128, 0.2, (0.002, 0.004))
    print(lab, "multires.2/.4 n300", a, "n1000", long, "| states 1e-6", b, "| states .01/.1", c, "| districts128 .2/.4", d, flush=True)
