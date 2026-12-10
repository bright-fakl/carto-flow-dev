"""Core of a zero fraction before and after. Usage: python make_figures.py before|after (run on main, then on the PR branch)."""
import json, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely

from carto_flow.proportional_cartogram import shrink

HERE = Path(__file__).parent
SQUARE = shapely.box(0, 0, 10, 10)
CASES = ([0, 1], [0, 0.4, 0.6])
data = HERE / "parts.json"
store = json.loads(data.read_text()) if data.exists() else {}
store[sys.argv[1]] = [[p.wkt for p in shrink(SQUARE, f)] for f in CASES]
data.write_text(json.dumps(store, indent=1))
if len(store) == 2:
    fig, axes = plt.subplots(2, 2, figsize=(8, 8))
    colors = ["C3", "C0", "0.75"]
    for row, name in enumerate(("before", "after")):
        for ax, fractions, wkts in zip(axes[row], CASES, store[name]):
            parts = [shapely.from_wkt(w) for w in wkts]
            for i in reversed(range(len(parts))):
                for poly in shapely.get_parts(parts[i]):
                    if not poly.is_empty:
                        ax.fill(*poly.exterior.xy, color=colors[i] if i else "C3", lw=0)
            core = parts[0]
            ax.set_title(f"{name}, fractions {fractions}\ncore area {core.area:.3f} (red)")
            ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout()
    fig.savefig(HERE / "fig_core.png", dpi=130)
