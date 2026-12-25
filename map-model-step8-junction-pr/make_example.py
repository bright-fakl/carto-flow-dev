"""Schematic of the two-junction case: the offset of K from J is drawn far larger than it is.

Run:  python make_example.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

X, J, K, Y, U = (0, 0), (7, 0), (5.8, 1.1), (10, 0), (5.8, 4)
FILL = {"A": "#92c5de", "B": "#f4a582", "C": "#b8e186"}
AREAS = {"A": [X, J, K, U, (0, 4)], "B": [(0, -3), (10, -3), Y, J, X], "C": [J, Y, (10, 4), U, K]}
LABEL = {"A": (2.5, 2.3), "B": (5, -1.8), "C": (8.3, 2.3)}
PANELS = (
    ("input: A and B share the edge X-J", [], []),
    ("before the fix: K is added to B only", [[X, J]], [[X, K, J]]),
    ("after the fix: K is not added", [], []),
)

fig, axes = plt.subplots(1, 3, figsize=(15, 5), constrained_layout=True)
for ax, (title, a_edges, b_edges) in zip(axes, PANELS, strict=True):
    for name, ring in AREAS.items():
        ax.fill(*zip(*ring), color=FILL[name])
        ax.text(*LABEL[name], name, fontsize=18, ha="center")
    for ring in ([X, J], [J, K], [K, U], [J, Y]):
        ax.plot(*zip(*ring), color="k", lw=1.5)
    for line in a_edges:
        ax.plot(*zip(*line), color="#2166ac", lw=4, label="A's edge X-J")
    for line in b_edges:
        ax.plot(*zip(*line), color="#d6604d", lw=4, ls="--", label="B's edges X-K, K-J")
    if a_edges:
        ax.legend(loc="lower left")
    for name, p, off in (("X", X, (0.15, -0.6)), ("J", J, (0, -0.6)), ("K", K, (-0.55, 0.15)), ("Y", Y, (-0.45, -0.6))):
        ax.plot(*p, "ko", ms=7)
        ax.text(p[0] + off[0], p[1] + off[1], name, fontsize=13)
    ax.set_title(title)
    ax.set_xlim(0, 10)
    ax.set_ylim(-3, 4)
    ax.set_aspect("equal")
    ax.set_axis_off()
fig.suptitle("Schematic: J and K are a few meters apart, X-J can be hundreds of kilometers long")
fig.savefig(Path(__file__).resolve().parent / "example.png", dpi=100)
