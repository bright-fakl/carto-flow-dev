"""Markdown tables of the metrics: uv run python tables.py > data/tables.md"""

from common import DATA, DATASETS, TITLES
from figures import records

recs = records(DATA)
cols = [
    ("area err mean %", lambda r: f"{100 * r['area_err_mean']:.2f}"),
    ("area err max %", lambda r: f"{100 * r['area_err_max']:.2f}"),
    ("IPQ mean", lambda r: f"{r['ipq_mean']:.3f}"),
    ("IPQ area-wt", lambda r: f"{r['ipq_area_weighted']:.3f}"),
    ("IPQ min", lambda r: f"{r['ipq_min']:.3f}"),
    ("1-IoU vs flow", lambda r: f"{r['one_minus_iou_mean']:.3f}"),
    ("centroid shift", lambda r: f"{r['centroid_shift_mean']:.3f}"),
    ("adj lost/gained", lambda r: f"{r['adj_lost']}/{r['adj_gained']}"),
    ("valid", lambda r: "yes" if r["valid"] else "NO"),
    ("time s", lambda r: f"{r['seconds']:.1f}"),
]
for name in DATASETS:
    print(f"\n### {TITLES[name]}\n")
    print("| run | " + " | ".join(c for c, _ in cols) + " |")
    print("|---|" + "---|" * len(cols))
    rows = [("input", recs.get((name, "input", None, None))), ("flow cartogram", recs.get((name, "flow", None, None))),
            ("Voronoi (power diagram) in flow outline", recs.get((name, "voronoi", None, None)))]
    for o in ["fixed", "pull", "free"]:
        for s in [0.0, 0.1, 0.25, 0.5, 0.75, 1.0]:
            rows.append((f"{o}, s={s:g}", recs.get((name, "st", o, s))))
    for label, r in rows:
        if r is None:
            continue
        print(f"| {label} | " + " | ".join(f(r) for _, f in cols) + " |")
