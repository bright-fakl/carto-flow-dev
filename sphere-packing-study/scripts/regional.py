import sys, time, warnings, numpy as np, pyproj
warnings.filterwarnings("ignore")
exec(open(sys.argv[1] + "/compare.py").read().split("world = load_world()")[0])
from carto_flow.data import load_world
w = load_world()
for cont in ("Africa", "South America"):
    part = w[w.continent == cont]
    c = part.union_all().centroid
    laea = f"+proj=laea +lat_0={c.y} +lon_0={c.x} +units=m"
    for name, preset in (("default", PackingLayout()), ("no compactness", PackingLayout(compactness=0))):
        flat = create_symbol_cartogram(part.to_crs(laea), "pop_est", layout=preset, show_progress=False)
        sph._place = packing(preset)
        ball = create_symbol_cartogram(part, "pop_est", layout=SphereLayout(), show_progress=False)
        f = flat.to_geodataframe(); g = ball.to_geodataframe()
        inv = pyproj.Proj(laea); x, y = inv(g._symbol_x.to_numpy(), g._symbol_y.to_numpy())
        radius = np.asarray(flat.layout_result.sizes)
        d = np.hypot(x - f._symbol_x, y - f._symbol_y) / np.median(radius)
        ratio = np.median(ball.layout_result.sizes / radius)
        print(f"{cont:14} {name:15} n={len(part)} size ratio sphere/flat {ratio:.3f}; position difference in median radii: median {np.median(d):.2f} max {np.max(d):.2f}")
