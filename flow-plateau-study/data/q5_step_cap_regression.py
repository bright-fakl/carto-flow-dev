exec(open(S + "/cap.py").read().split('for name in')[0])
for name in ("states", "districts"):
    g = load(name); go(g, 0.125, None, n=3)
    for tol in [(0.05,0.10),(0.01,0.02),(0.001,0.01),(0.0001,0.001),(1e-6,1e-6)]:
        for grid in (256,) if tol != (1e-6,1e-6) else (128, 512):
            row = [f"{lab}: {go(g, 0.125, a, tol=tol, n=1500, stall=300, grid=grid)}" for lab, a in (("base", None), ("cap1", 1.0), ("cap2", 2.0))]
            print(name, tol, grid, " | ".join(row), flush=True)
