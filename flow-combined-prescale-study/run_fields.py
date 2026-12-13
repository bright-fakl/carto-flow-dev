"""The scaling velocity field against its density form, on the sphere.

    uv run python run_fields.py fields world|us grid     initial fields and figure
    uv run python run_fields.py morph world|us grid      the morph with parts of the field removed
"""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import SymLogNorm
import gsphere
from carto_flow.flow_cartogram.sphere import SphereVelocityComputer, from_plane, sphere_grid
import run_sphere_outline as so
from run_conformal import equal_earth

warnings.simplefilter("ignore")
BASE = dict(source="log", by_polygon=True, shape_keeping=True)


def scaling_run(geometries, values, grid, n_iter=3000, **kw):
    options = {**BASE, "follow": 2000e3, **kw}
    return gsphere.morph(list(geometries), values, grid=grid, n_iter=n_iter, stall_patience=None, **options)


def rms(e, n, weight, where):
    return float(np.sqrt(((e**2 + n**2) * weight)[where].sum() / weight[where].sum()))


def fields(which, grid):
    names, geometries, values = so.load(which)
    solver = SphereVelocityComputer(sphere_grid(grid))
    ny, nx = solver.ny, solver.nx
    weight = np.repeat(solver.cos[:, None], nx, 1)
    lon, lat = np.meshgrid(np.linspace(-180, 180, nx + 1), np.linspace(-90, 90, ny + 1))
    xy = equal_earth(np.column_stack([lon.ravel(), lat.ravel()]))
    X, Y = xy[:, 0].reshape(lon.shape), xy[:, 1].reshape(lat.shape)

    # the check of the two operators: the field of a density, sent through divergence and solver again
    probe = np.exp(-(((np.linspace(-1.5, 1.5, ny)[:, None] - 0.5) ** 2 + (np.linspace(-3, 3, nx)[None, :]) ** 2) / 0.1))
    e0, n0 = solver.compute(probe)
    e1, n1 = solver.compute(gsphere.divergence(e0, n0))
    every = np.ones((ny, nx), bool)
    print(f"operator check: a gradient field comes back with relative error {rms(e1 - e0, n1 - n0, weight, every) / rms(e0, n0, weight, every):.3f}")

    out = {}
    for label, kw in (("with push and riding along", {}), ("scaling and blend only", dict(push=False, follow=None))):
        _, _, info = scaling_run(geometries, values, grid, n_iter=1, capture=True, **kw)
        e, n, mask = info["first_field"]
        density = gsphere.divergence(e, n)
        ge, gn = solver.compute(density)
        land = mask >= 0
        share = {k: rms(e - ge, n - gn, weight, w) / rms(e, n, weight, w) for k, w in (("everywhere", every), ("on land", land))}
        cosine = float(((e * ge + n * gn) * weight)[land].sum() / np.sqrt(((e**2 + n**2) * weight)[land].sum() * ((ge**2 + gn**2) * weight)[land].sum()))
        print(f"{which} {grid} {label}: part a density cannot carry, rms relative to the field: everywhere {share['everywhere']:.2f}, "
              f"on land {share['on land']:.2f} (alignment on land {cosine:.2f})", flush=True)
        out[label] = (e, n, ge, gn, density, mask)

    before = list(from_plane(geometries))
    fig, axes = plt.subplots(len(out), 4, figsize=(34, (6.5 if which == "world" else 7) * len(out)), constrained_layout=True, squeeze=False)
    for row, (label, (e, n, ge, gn, density, mask)) in enumerate(out.items()):
        top = np.percentile(np.hypot(e, n)[mask >= 0], 99)
        d = np.percentile(np.abs(density), 99.5)
        panels = [("density of the scaling field (its divergence)", density, None, None, dict(cmap="RdBu_r", norm=SymLogNorm(d / 30, vmin=-d, vmax=d))),
                  ("scaling field", np.hypot(e, n), e, n, dict(cmap="viridis", vmin=0, vmax=top)),
                  ("velocity of that density (what the solver gives back)", np.hypot(ge, gn), ge, gn, dict(cmap="viridis", vmin=0, vmax=top)),
                  ("difference: the part a density cannot carry", np.hypot(e - ge, n - gn), e - ge, n - gn, dict(cmap="viridis", vmin=0, vmax=top))]
        for ax, (title, image, u, v, style) in zip(axes[row], panels):
            ax.pcolormesh(X, Y, image, shading="flat", rasterized=True, **style)
            for g in before:
                for part in shapely.get_parts(shapely.transform(g, equal_earth)):
                    if part.geom_type == "Polygon":
                        ax.plot(*part.exterior.xy, color="black", linewidth=0.3)
            if u is not None:  # arrows on a coarse sample of the cells, in map coordinates
                step = max(nx // 48, 1)
                j, i = np.meshgrid(np.arange(step // 2, ny, step), np.arange(step // 2, nx, step), indexing="ij")
                p = np.column_stack([-180 + (i.ravel() + 0.5) * 360 / nx, -90 + (j.ravel() + 0.5) * 180 / ny])
                moved = p + 1e-3 * np.column_stack([u[j.ravel(), i.ravel()] / np.cos(np.radians(p[:, 1])), v[j.ravel(), i.ravel()]]) / top
                a = equal_earth(p)
                delta = (equal_earth(moved) - a) / (1e-3 * np.radians(1) * 6371e3)
                ax.quiver(a[:, 0], a[:, 1], delta[:, 0], delta[:, 1], color="white", scale=45, width=0.0012)
            ax.set_title(f"{title}\n{label}", fontsize=13)
            ax.set_aspect("equal"); ax.axis("off")
            if which == "us":
                c = equal_earth(np.array([[-180, 10], [-50, 10], [-180, 80], [-50, 80]]))
                ax.set_xlim(c[:, 0].min(), c[:, 0].max()); ax.set_ylim(c[:, 1].min(), c[:, 1].max())
    fig.savefig(f"fields_density_{which}_{grid}.png", dpi=80)


def morphs(which, grid):
    names, geometries, values = so.load(which)
    before = list(from_plane(geometries))
    results = {}
    for label, kw in (("scaling field", {}), ("its density only", dict(project=True)),
                      ("no push", dict(push=False)), ("no push, no riding along", dict(push=False, follow=None))):
        try:
            cart, inp, info = scaling_run(geometries, values, grid, **kw)
        except Exception as e:
            print(f"{which} {grid} {label:26s} failed: {str(e)[:100]}", flush=True)
            continue
        out = list(cart.get_geometry())
        err = cart.get_errors()
        after = list(from_plane(out))
        overlap = float(100 * so.M.overlap(list(shapely.make_valid(np.array(out, dtype=object))))[0])
        status = str(cart.status).split(".")[-1].lower()
        shapes = so.score(names, before, after, which)
        results[label] = (before, after, dict(status=status, it=int(cart.last.iteration), mean=float(err.mean_error_pct), max=float(err.max_error_pct),
                                              seconds=info["seconds"], overlap=overlap, invalid=sum(not g.is_valid for g in out), first=None, shapes=shapes))
        print(f"{which} {grid} {label:26s} {status:10s} it {cart.last.iteration:4d} max {err.max_error_pct:.3g}% overlap {overlap:.2f}% "
              f"{info['seconds']:5.1f} s {shapes}", flush=True)
    pickle.dump(results, open(f"fieldmorph_{which}_{grid}.pkl", "wb"))
    fig, axes = plt.subplots(1, len(results), figsize=(8 * len(results), 6 if which == "world" else 7), constrained_layout=True, squeeze=False)
    for ax, (label, (_, after, info)) in zip(axes[0], results.items()):
        for i, g in enumerate(after):
            for part in shapely.get_parts(shapely.transform(g, equal_earth)):
                if part.geom_type == "Polygon":
                    ax.fill(*part.exterior.xy, facecolor=plt.get_cmap("tab20")(i % 20), edgecolor="black", linewidth=0.25)
        ax.set_title(f"{label}: {info['status']}, overlap {info['overlap']:.1f}%\n" + ", ".join(f"{k} {v}" for k, v in list(info["shapes"].items())[:3]), fontsize=11)
        ax.set_aspect("equal"); ax.axis("off")
        if which == "us":
            c = equal_earth(np.array([[-180, 10], [-50, 10], [-180, 75], [-50, 75]]))
            ax.set_xlim(c[:, 0].min(), c[:, 0].max()); ax.set_ylim(c[:, 1].min(), c[:, 1].max())
    fig.savefig(f"fieldmorph_{which}_{grid}.png", dpi=70)


if __name__ == "__main__":
    {"fields": fields, "morph": morphs}[sys.argv[1]](sys.argv[2], int(sys.argv[3]))
