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

def fields(P):
    """raw field and weight of every group at the points P"""
    pts = shapely.points(P)
    v = [rate[k] * (P - cen[k]) for k in range(len(comps))]
    w = [(ell**2 / (shapely.distance(union[k], pts) ** 2 + ell**2)) ** 2 for k in range(len(comps))]
    return v, w

def evaluate(P):
    v, w = fields(P)
    num = sum(wk[:, None] * vk for wk, vk in zip(w, v, strict=True))
    den = sum(w)
    return dict(raw_lo=v[LO], raw_up=v[UP], loc_lo=w[LO][:, None] * v[LO], loc_up=w[UP][:, None] * v[UP],
                avg=num / den[:, None], sum=num, w_lo=w[LO], w_up=w[UP])

probe = np.array([[9.05, 3.5]])
e = evaluate(probe)
print("at (9.05, 3.5), middle of the outermost right gap:")
for key in ("raw_lo", "raw_up", "avg", "sum"):
    print(f"   {key:7s} ({e[key][0, 0]:+.2f}, {e[key][0, 1]:+.2f})")
print(f"   weights lower {e['w_lo'][0]:.2f} upper {e['w_up'][0]:.2f}")

def arrows(ax, P, V, scale, title, xlim, ylim):
    """arrow length in map units = V / scale; the reference arrow under every panel has length 2 in V"""
    M.draw(ax, geoms[:2], ["#9ecae1", "#fdae6b"], lw=0.5)
    q = ax.quiver(P[:, 0], P[:, 1], V[:, 0], V[:, 1], scale=scale, scale_units="xy", angles="xy", width=0.0022, color="black")
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_title(title, fontsize=12)
    ax.quiverkey(q, 0.78, 0.028, 2.0, "velocity 2", labelpos="E", coordinates="axes")

def grid(xlim, ylim, nx, ny):
    X, Y = np.meshgrid(np.linspace(*xlim, nx), np.linspace(*ylim, ny))
    return np.column_stack([X.ravel(), Y.ravel()])

# --- whole combs
xl, yl = (-1.5, 11.5), (-1.5, 9.5)
P = grid((-0.9, 10.9), (-0.9, 8.9), 25, 21)
E = evaluate(P)
fig, axs = plt.subplots(2, 3, figsize=(19, 11.5))
for ax, key, title in zip(axs.ravel(), ("raw_lo", "raw_up", "avg", "loc_lo", "loc_up", "sum"),
                          ("Lower comb: scaling field (grows)", "Upper comb: scaling field (shrinks)", "Weighted average (used in the prototypes)",
                           "Lower comb: field x weight", "Upper comb: field x weight", "Simple sum of the two weighted fields"), strict=True):
    arrows(ax, P, E[key], 4.0, title, xl, yl)
plt.tight_layout(); plt.savefig("fields_combs.png", dpi=90, bbox_inches="tight"); plt.close()

# --- one tooth pair and its two gaps
xl, yl = (6.9, 10.4), (2.6, 4.4)
P = grid((7.0, 10.3), (2.8, 4.2), 45, 6)
E = evaluate(P)
fig, axs = plt.subplots(3, 2, figsize=(17, 13.5))
for ax, key, title in zip(axs.ravel(), ("raw_lo", "raw_up", "loc_lo", "loc_up", "avg", "sum"),
                          ("Lower comb: scaling field", "Upper comb: scaling field", "Lower comb: field x weight", "Upper comb: field x weight",
                           "Weighted average", "Simple sum"), strict=True):
    arrows(ax, P, E[key], 14.0, title, xl, yl)
fig.suptitle("Zoomed: arrows are drawn 3.5 times shorter per unit of velocity than on the whole combs")
plt.tight_layout(); plt.savefig("fields_tooth.png", dpi=90, bbox_inches="tight"); plt.close()

# --- what moves the vertices in the first iteration of the combined loop
opts = MorphOptions()
g = opts.get_grid(opts._calculate_bounds_from_geometries(geoms))
V = np.array([values[list(c)].sum() for c in comps]); A = np.array([areas[list(c)].sum() for c in comps])
vc = VelocityComputerFFTW(g, Dx=opts.Dx, Dy=opts.Dy)
xl, yl = (-1.5, 11.5), (-1.5, 9.5)
P = grid((-0.9, 10.9), (-0.9, 8.9), 25, 21)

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
fig, axs = plt.subplots(1, 3, figsize=(19, 6))
for ax, V_, title in zip(axs, (group, within, normal), ("Combined loop: blended scaling",
                         "Combined loop: morph field within each group (zero here)", "Normal morph field (takes over in test 9)"), strict=True):
    arrows(ax, P, 50 * V_, 4.0, title, xl, yl)
fig.suptitle("First iteration, as velocity (movement x 50); same arrow scale as the field figure of the whole combs")
plt.tight_layout(); plt.savefig("fields_loop.png", dpi=90, bbox_inches="tight"); plt.close()
print("largest movement in one iteration: scaling %.3f, within-group morph %.3f, normal morph %.3f" % tuple(np.linalg.norm(x, axis=1).max() for x in (group, within, normal)))
