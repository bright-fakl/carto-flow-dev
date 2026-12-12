exec(open("more.py").read().split("for ell, n in")[0])
out, info = combined_morph(g, v, comps, ell=0.02, every=3, push=True, n_iter=1200)
report("combined 0.02 push, up to 1200 it", out, info["seconds"], f"it {info['iterations']} best {info['best_iteration']} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g}")
