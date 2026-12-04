"""Second version against the faster version at stickiness 1, and the named border lengths per stickiness."""
import pickle
import sys
from pathlib import Path

import matplotlib
import numpy as np
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "v2"))
import figures as F  # noqa: E402


def new(case, vn):
    d = pickle.loads((HERE / "data" / f"res_{case}_{vn}_st3.pkl").read_bytes())
    return [shapely.from_wkb(b) for b in d["geoms"]]


ROWS = [["eq-s-america", "eq-asia", "eq-europe"], ["eq-africa", "pop-europe", "pop-us"]]
for k, cases in enumerate(ROWS, 1):
    fig, axs = plt.subplots(len(cases), 3, figsize=(18, 6.4 * len(cases)))
    for row, case in zip(axs, cases):
        flow = F.E.geoms_of(case, "flow")
        for ax, (g, t) in zip(row, [(flow, "flow cartogram"), (F.load(case, "k1")[0], "second version"),
                                    (new(case, "k1"), "faster version")]):
            F.draw(ax, case, g, flow, f"{F.E.CASES[case]['title']}: {t}", fs=7)
    plt.tight_layout()
    plt.savefig(HERE / f"compare_{k}.png", dpi=75)
    plt.close(fig)

for case, a, b in [("eq-europe", "DNK", "DEU"), ("pop-europe", "Denm", "Germ"), ("eq-africa", "MOR", "ALG")]:
    lab = F.E.CASES[case]["labels"]
    for vn in ["k1", "k0.5", "k0"]:
        for tag, g in [("second", F.load(case, vn)[0]), ("faster", new(case, vn))]:
            unit = np.sqrt(np.mean([x.area for x in g]))
            L = g[lab.index(a)].boundary.intersection(g[lab.index(b)].buffer(unit * 1e-4)).length
            print(case, a, b, vn, tag, round(L / unit, 3))
