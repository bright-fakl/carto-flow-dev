exec(open("more.py").read().split("for ell, n in")[0])
for label, kw in (("recompute every 3", dict(every=3)), ("step 0.1", dict(step=0.1, n_iter=800)), ("step 0.4", dict(step=0.4)),
                  ("every 3, step 0.4, no ramp limit", dict(every=3, step=0.4, ramp=100))):
    out, info = combined_morph(g, v, comps, ell=0.02, **kw)
    report(label, out, info["seconds"], f"it {info['iterations']} best {info['best_iteration']} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g}")
