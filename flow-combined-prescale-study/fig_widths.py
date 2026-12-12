"""Gaussian drop-off of several widths on the combs: each comb's localized field and their plain average."""
exec(open("fig_fields.py").read().split("# --- power law: whole combs")[0])

widths = (0.18, 0.5, 1.0, 2.0)
v, _ = fields(P)
d = [shapely.distance(union[k], shapely.points(P)) for k in (LO, UP)]
fig, axs = plt.subplots(len(widths), 3, figsize=(WIDE, 6.3 * len(widths)))
for i, s in enumerate(widths):
    lo, up = (np.exp(-((dk / s) ** 2))[:, None] * v[k] for dk, k in zip(d, (LO, UP), strict=True))
    for ax, V_, title in zip(axs[i], (lo, up, (lo + up) / 2), ("Lower comb", "Upper comb", "Average"), strict=True):
        arrows(ax, P, V_, f"{title}, Gaussian width {s}", **whole)
save(fig, "fields_widths.png", "Gaussian drop-off, wider from top to bottom.")
