"""Figures of the page: input, main and branch of ``compact_coverage``, with the input outline beside each result.

Usage: ``python figures.py MAIN_SRC BRANCH_SRC MERGE_SRC``, three ``src`` directories of carto-flow: main, the branch,
and commit 3b0cee2 of the branch (the point merge that was reverted).
"""

import os
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent

COMPUTE = """
import pickle, sys, warnings
warnings.simplefilter("ignore")
import carto_flow.data as data
from carto_flow import compact_coverage
states = data.load_us_states()
out = {"states": states, "world": data.load_world()}
for strength in (0.3, 0.8):
    out[f"states {strength}"] = compact_coverage(states, strength).to_geodataframe()
out["world 0.3"] = compact_coverage(out["world"], 0.3).to_geodataframe()
pickle.dump(out, open(sys.argv[1], "wb"))
"""


def compute(source):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "out.pkl"
        subprocess.run([sys.executable, "-c", COMPUTE, path], env={**os.environ, "PYTHONPATH": source}, check=True)
        return pickle.loads(path.read_bytes())


def draw(ax, frame, outline, title, window):
    frame.plot(ax=ax, color="#dddddd", edgecolor="#333333", linewidth=0.5)
    if "name" in frame and title and (frame["name"] == "Tennessee").any():
        frame[frame["name"] == "Tennessee"].plot(ax=ax, color="#e8a33d", edgecolor="#333333", linewidth=0.5)
    outline.boundary.plot(ax=ax, color="#1f5fbf", linewidth=0.5, linestyle="--")
    ax.set_title(title, fontsize=9)
    ax.set_xlim(*window[0])
    ax.set_ylim(*window[1])
    ax.set_axis_off()


def figure(name, rows, main, branch, outline_key, window, size, crs=None, label_branch="this PR"):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(rows), 3, figsize=size, squeeze=False)
    for row, (label, key) in zip(axes, rows, strict=True):
        source = main[outline_key] if crs is None else main[outline_key].to_crs(crs)
        for ax, frame, title in zip(row, (source, main[key], branch[key]), ("input", "main", label_branch), strict=True):
            if crs is not None and title != "input":
                frame = frame.to_crs(crs)
            empty = int(frame.geometry.is_empty.sum())
            note = "" if title == "input" else f" ({empty} empty)"
            draw(ax, frame, source, f"{label}: {title}{note}", window)
    fig.tight_layout()
    fig.savefig(HERE / name, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    import matplotlib

    matplotlib.use("Agg")
    main, branch = compute(sys.argv[1]), compute(sys.argv[2])
    conus = ((-2.5e6, 2.4e6), (2.0e5, 3.3e6))
    figure(
        "states.png",
        [("strength 0.3", "states 0.3"), ("strength 0.8", "states 0.8")],
        main, branch, "states", conus, (13, 6), crs=5070,
    )
    east = ((0.2e6, 2.0e6), (1.0e6, 2.3e6))
    figure("tennessee.png", [("strength 0.3", "states 0.3")], main, branch, "states", east, (13, 3.6), crs=5070)
    afro = ((-20, 110), (-35, 72))
    figure("world.png", [("strength 0.3", "world 0.3")], main, branch, "world", afro, (14, 4.6))
    merge = compute(sys.argv[3])
    figure(
        "world-point-merge.png", [("strength 0.3", "world 0.3")], main, merge, "world", afro, (14, 4.6),
        label_branch="point merge (reverted)",
    )
