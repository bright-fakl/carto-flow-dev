"""Check of the tension hypothesis: analytic two-region family and the solver on two squares.

Writes hypothesis.png and prints the numbers.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).parent))
import st2  # noqa: E402

HERE = Path(__file__).parent


def family(theta, A=1.0):
    """Symmetric two-region shape: each region is a circular arc of central angle theta closed by a flat shared
    wall. Returns (outline length per region, shared wall length)."""
    R = np.sqrt(2 * A / (theta - np.sin(theta)))
    return R * theta, 2 * R * np.sin(theta / 2)


def energy(theta, lam):
    arc, wall = family(theta)
    return 2 * (arc + lam / 2 * wall) ** 2 / (4 * np.pi * 1.0)


th = np.linspace(np.pi * 1.0001, 2 * np.pi * 0.99999, 2000)
fig, axs = plt.subplots(2, 4, figsize=(20, 9))
ax = axs[0, 0]
for lam in (1.0, 1.25, 1.5, 1.75, 2.0):
    arc, wall = family(th)
    E = energy(th, lam)
    ax.plot(wall, E, label=f"lam = {lam}")
    i = np.argmin(E)
    print(f"lam {lam}: optimal wall / sqrt(A) = {wall[i]:.3f}, outer arc angle {np.degrees(th[i]):.1f} deg, E = {E[i]:.4f}, "
          f"E(separate disks) = 2.0000; Young contact angle between outline arcs = {np.degrees(2 * np.arccos(min(lam / 2, 1))):.1f} deg")
ax.set_xlabel("shared wall length / sqrt(region area)")
ax.set_ylabel("energy (2 = two separate disks)")
ax.set_title("two equal regions, lens family:\nE = sum (outline + lam/2 shared)^2 / (4 pi A)")
ax.legend()
ax.set_ylim(1.55, 2.6)

# solver: two unit squares, free outline (s = 1, no anchor)
cases = [("equal, P^2/T, lam=2 (v1)", 1.0, 2.0, "q2"), ("equal, uniform, lam=1.5", 1.0, 1.5, "foam"),
         ("equal, uniform, lam=1", 1.0, 1.0, "foam"), ("1:9, P^2/T, lam=1", 3.0, 1.0, "q2"),
         ("1:9, uniform, lam=1", 3.0, 1.0, "foam"), ("1:25, uniform, lam=1", 5.0, 1.0, "foam"),
         ("1:25, uniform, lam=1.5", 5.0, 1.5, "foam")]
for ax, (title, w, lam, form) in zip(axs.ravel()[1:], cases):
    g = [shapely.segmentize(b, 0.01) for b in (shapely.box(-w, 0, 0, w), shapely.box(0, 0, 1, 1))]  # big left, unit right
    vals = np.array([w * w, 1.0])
    out, stt = st2.run(g, vals, lam=lam, s=1.0, mu=0.0, max_iter=1500, form=form)
    shared = out[0].intersection(out[1]).length
    ipq = [4 * np.pi * x.area / x.length**2 for x in out]
    for x, c in zip(out, ["#8ab", "#e96"]):
        ax.fill(*x.exterior.xy, fc=c, ec="k", lw=0.8)
    ax.set_aspect("equal")
    ax.axis("off")
    msg = f"{title}\nshared border / sqrt(small area) {shared / np.sqrt(out[1].area):.3f}, compactness {ipq[0]:.3f} / {ipq[1]:.3f}"
    ax.set_title(msg, fontsize=9)
    print(msg.replace("\n", ": "), stt["iterations"], f"{stt['seconds']:.1f}s", flush=True)
plt.tight_layout()
plt.savefig(HERE / "hypothesis.png", dpi=70)
