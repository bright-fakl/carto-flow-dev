"""The scaling fields of the two combs, their blend, and the morph field of the combined loop, on the input shapes."""
import sys
sys.path.insert(0, "../flow-prescale-study")
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, synthetic as Sy
from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from scipy.interpolate import RegularGridInterpolator as R

_, geoms, values = Sy.cases()[2]
comps = Sy.compute_connected_components(geoms)[1]
areas = np.array([g.area for g in geoms])
L = np.sqrt(areas.sum())
ell = 0.02 * L
td = values.sum() / areas.sum()
group_of = {i: k for k, c in enumerate(comps) for i in c}
LO, UP = group_of[0], group_of[1]
union = [shapely.union_all([geoms[i] for i in c]) for c in comps]
cen = [np.array([u.centroid.x, u.centroid.y]) for u in union]
rate = [0.5 * np.log(values[list(c)].sum() / td / areas[list(c)].sum()) for c in comps]  # log length scale per unit time
print(f"blending distance {ell:.3f}")
for name, k in (("lower", LO), ("upper", UP)):
    print(f"{name}: center ({cen[k][0]:.2f}, {cen[k][1]:.2f}), rate {rate[k]:+.3f}, target length factor {np.exp(rate[k]):.2f}")

def fields(P, shape="power"):
    """raw field and weight of every group at the points P; shape of the drop-off: "power" or "gauss" """
    pts = shapely.points(P)
    v = [rate[k] * (P - cen[k]) for k in range(len(comps))]
    d = [shapely.distance(union[k], pts) for k in range(len(comps))]
    if shape == "power":
        w = [(ell**2 / (dk**2 + ell**2)) ** 2 for dk in d]
    else:  # the Gaussian of test 10: one half at the same distance as the power law
        w = [np.exp(-((dk / (0.773 * ell)) ** 2)) for dk in d]
    return v, w

def evaluate(P, shape="power"):
    v, w = fields(P, shape)
    num = sum(wk[:, None] * vk for wk, vk in zip(w, v, strict=True))
    den = sum(w)
    return dict(raw_lo=v[LO], raw_up=v[UP], loc_lo=w[LO][:, None] * v[LO], loc_up=w[UP][:, None] * v[UP],
                avg=num / np.maximum(den, 1e-300)[:, None], sum=num, w_lo=w[LO], w_up=w[UP])

probe = np.array([[9.05, 3.5]])
for shape in ("power", "gauss"):
    e = evaluate(probe, shape)
    print(f"{shape} at (9.05, 3.5): weights {e['w_lo'][0]:.2f} {e['w_up'][0]:.2f}, average ({e['avg'][0, 0]:+.2f}, {e['avg'][0, 1]:+.2f}), sum ({e['sum'][0, 0]:+.2f}, {e['sum'][0, 1]:+.2f})")

# One arrow scale for every panel of every figure, in units of velocity per inch of paper, so that equal velocities
# have equal arrow lengths also between figures and zooms.
PER_INCH = 9.0

def arrows(ax, P, V, title, xlim, ylim):
    M.draw(ax, geoms[:2], ["#9ecae1", "#fdae6b"], lw=0.5)
    q = ax.quiver(P[:, 0], P[:, 1], V[:, 0], V[:, 1], scale=PER_INCH, scale_units="inches", units="inches", width=0.011,
                  angles="xy", color="black")
    for k, color in ((LO, "#08519c"), (UP, "#a63603")):
        ax.plot(*cen[k], marker="X", ms=11, mfc=color, mec="white", zorder=5)
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_title(title, fontsize=12)
    ax.quiverkey(q, 0.8, 0.03, 2.0, "velocity 2", labelpos="E", coordinates="axes")

def grid(xlim, ylim, nx, ny):
    X, Y = np.meshgrid(np.linspace(*xlim, nx), np.linspace(*ylim, ny))
    return np.column_stack([X.ravel(), Y.ravel()])

def save(fig, name, note):
    fig.suptitle(note + "  Crosses: the center each comb scales about (blue lower, orange upper). One arrow scale in all figures.", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.98)); fig.savefig(name, dpi=90); plt.close(fig)

WIDE = 19  # every figure has this width in inches
PARTS = (("loc_lo", "Lower comb: field x weight"), ("loc_up", "Upper comb: field x weight"), ("avg", "Weighted average"), ("sum", "Simple sum"))
whole = dict(xlim=(-1.8, 11.8), ylim=(-1.8, 9.8))
P = grid((-0.9, 10.9), (-0.9, 8.9), 25, 21)
tooth = dict(xlim=(6.9, 10.4), ylim=(2.6, 4.4))
Q = grid((7.0, 10.3), (2.8, 4.2), 24, 6)

# --- power law: whole combs, and one tooth pair with its two gaps
for name, pts, lim, cols, rows, size, note in (
        ("fields_combs.png", P, whole, 3, ("raw_lo", "raw_up", "avg", "loc_lo", "loc_up", "sum"), (WIDE, 12.6), "Power-law drop-off."),
        ("fields_tooth.png", Q, tooth, 2, ("raw_lo", "raw_up", "loc_lo", "loc_up", "avg", "sum"), (WIDE, 15), "Power-law drop-off, around one tooth.")):
    E = evaluate(pts)
    titles = dict(PARTS, raw_lo="Lower comb: scaling field (grows)", raw_up="Upper comb: scaling field (shrinks)")
    fig, axs = plt.subplots(6 // cols, cols, figsize=size)
    for ax, key in zip(axs.ravel(), rows, strict=True):
        arrows(ax, pts, E[key], titles[key], **lim)
    save(fig, name, note)

# --- the two drop-offs side by side
for name, pts, lim, height, note in (("fields_gauss.png", P, whole, 29, "Power law (left) and Gaussian (right)."),
                                     ("fields_gauss_tooth.png", Q, tooth, 20, "Power law (left) and Gaussian (right), around one tooth.")):
    fig, axs = plt.subplots(len(PARTS), 2, figsize=(WIDE, height))
    for j, (shape, label) in enumerate((("power", "power law"), ("gauss", "Gaussian"))):
        E = evaluate(pts, shape)
        for i, (key, title) in enumerate(PARTS):
            arrows(axs[i, j], pts, E[key], f"{title}, {label}", **lim)
    save(fig, name, note)

# --- the two combs only: full fields and Gaussian-localized fields, each with their plain average (no normalization)
E = evaluate(P, "gauss")
lo, up, glo, gup = E["raw_lo"], E["raw_up"], E["loc_lo"], E["loc_up"]
fig, axs = plt.subplots(2, 3, figsize=(WIDE, 12.6))
for ax, V_, title in zip(axs.ravel(), (lo, up, (lo + up) / 2, glo, gup, (glo + gup) / 2), (
        "Lower comb: full scaling field", "Upper comb: full scaling field", "Average of the two full fields",
        "Lower comb: Gaussian drop-off", "Upper comb: Gaussian drop-off", "Average of the two Gaussian fields"), strict=True):
    arrows(ax, P, V_, title, **whole)
save(fig, "fields_simple.png", "Full fields (top) and with a Gaussian drop-off (bottom).")

# --- what moves the vertices in the first iteration of the combined loop
opts = MorphOptions()
g = opts.get_grid(opts._calculate_bounds_from_geometries(geoms))
V = np.array([values[list(c)].sum() for c in comps]); A = np.array([areas[list(c)].sum() for c in comps])
vc = VelocityComputerFFTW(g, Dx=opts.Dx, Dy=opts.Dy)
def morph_step(column, mean_density):
    """movement of the points P in one iteration of the morph, for the given values and reference density"""
    vx, vy = vc.compute(compute_density_field_from_geometries(geoms, column, g, mean_density))
    top = max(np.abs(vx).max(), np.abs(vy).max())
    if top < 1e-8:
        return np.zeros_like(P)
    f = opts.dt * min(g.dx, g.dy) / top
    return f * np.column_stack([R((g.y_coords, g.x_coords), c, bounds_error=False, fill_value=0.0)(P[:, ::-1]) for c in (vx, vy)])

within = morph_step(np.array([values[i] / (V[group_of[i]] / A[group_of[i]]) for i in range(len(geoms))]), 1.0)
normal = morph_step(values, td)
v, w = fields(P)
group = sum(w[k][:, None] * (np.exp(rate[k] / 50) - 1) * (P - cen[k]) for k in range(len(comps))) / sum(w)[:, None]
fig, axs = plt.subplots(1, 3, figsize=(WIDE, 6.3))
for ax, V_, title in zip(axs, (group, within, normal), ("Combined loop: blended scaling (power law)",
                         "Combined loop: morph field within each group (zero here)", "Normal morph field (takes over in test 9)"), strict=True):
    arrows(ax, P, 50 * V_, title, **whole)  # one iteration is 1/50 of the unit time of the scaling rates
save(fig, "fields_loop.png", "First iteration, as velocity (movement x 50).")
print("largest movement in one iteration: scaling %.3f, within-group morph %.3f, normal morph %.3f" % tuple(np.linalg.norm(x, axis=1).max() for x in (group, within, normal)))
