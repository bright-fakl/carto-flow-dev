"""A ring of three vertices near the South Pole whose first edge passes 180 degrees of longitude."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from common import RADIUS
from edges_lib import area, edge_points, near

t = np.linspace(0, 1, 4001)
lats = (-85.0, -85.0, -82.0)

def ring(d):
    return np.radians([0.0, d, 270.0]), np.sin(np.radians(lats))

fig = plt.figure(figsize=(12, 4.2))
for i, d in enumerate((170.0, 190.0)):
    ax = fig.add_subplot(1, 3, i + 1)
    lon, z = ring(d)
    for kind, style, label in (("equal-area", "-", "straight in (longitude, sin latitude)"), ("great circle", "--", "great circle")):
        l, zz = edge_points(lon, z, kind, t)
        l, zz = np.append(l.ravel(), l.ravel()[0]), np.append(zz.ravel(), zz.ravel()[0])
        r = np.degrees(np.pi / 2 + np.arcsin(zz))
        ax.plot(r * np.sin(l), r * np.cos(l), style, label=label)
    ax.plot(0, 0, "k+", ms=10)
    ax.set_title(f"vertex 2 at longitude {d:.0f}")
    ax.set_aspect("equal")
    ax.set_xlim(-11, 11)
    ax.set_ylim(-11, 11)
    ax.set_xticks([])
    ax.set_yticks([])
    if i == 0:
        ax.legend(fontsize=8, loc="lower left")
ax = fig.add_subplot(1, 3, 3)
d = np.linspace(150, 210, 241) + 0.01
for kind, style in (("equal-area", "-"), ("great circle", "--")):
    values = []
    for value in d:
        lon, z = ring(value)
        l, zz = edge_points(lon, z, kind, t[:-1])
        values.append(near(area(l.ravel(), zz.ravel())) * RADIUS**2 / 1e12)
    values = np.array(values)
    values[np.r_[False, np.abs(np.diff(values)) > 0.2]] = np.nan
    ax.plot(d, values, style, label=kind)
ax.set_xlabel("longitude of vertex 2 (degrees)")
ax.set_ylabel("signed area left of the ring (million km²)")
ax.set_title("area")
fig.tight_layout()
fig.savefig(Path(__file__).parents[1] / "pole_edge.png", dpi=130)
