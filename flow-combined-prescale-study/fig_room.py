"""Today, fixed reach 0.1, room q=0.5 and scaling side by side, from the pickles of run_room.py."""
import pickle
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from run_circles import paint

ROWS = [("us", 512), ("world", 512), ("world", 1024)]
COLS = ["today", "reach 0.1", "room q=0.5", "scaling"]
fig, axes = plt.subplots(3, 4, figsize=(24, 15), constrained_layout=True)
for row, (case, grid) in enumerate(ROWS):
    saved = pickle.load(open(f"room_{case}_{grid}.pkl", "rb"))
    for col, name in enumerate(COLS):
        out, info, sh = saved[case, name]
        ax = axes[row, col]
        paint(ax, out, [plt.cm.tab20(i % 20) for i in range(len(out))])
        keys = ("Alaska", "contiguous U") if case == "us" else ("Canada", "Greenland", "Japan", "Australia")
        text = ", ".join(f"{k.split()[0]} {sh.get(k)}" for k in keys)
        ax.set_title(f"{case} {grid}, {name}\n{info['status']}, mean {info['mean']:.2f}%, max {info['max']:.0f}%, {info['seconds']:.0f} s\n{text}", fontsize=11)
fig.savefig("room_compare.png", dpi=75)
