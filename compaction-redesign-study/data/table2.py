"""Markdown tables of the predictability metrics of all methods -> data/summary_tables.md."""
import numpy as np

import lib2
import sweep2
from analyze2 import determinism, load, quality, sweep_metrics

METHODS = ["cur", "Z", "Z1", "ZB", "ZS", "ZC", "Z2", "ZO2", "ZC2", "M"]
CASES = ["sa", "us", "eu", "af"]
out = []
for par in ["stickiness", "strength", "coast_weight", "release"]:
    out.append(f"\n### {par}\n")
    out.append("rho_B / mono5 / returns / flips mean, max / worst IoU / jump\n")
    out.append("| method | " + " | ".join(CASES) + " |")
    out.append("|---|" + "---|" * len(CASES))
    for m in METHODS:
        if par not in sweep2.method_params(m):
            continue
        cells = []
        for c in CASES:
            R = load(m, c)
            if R is None:
                cells.append("")
                continue
            s = sweep_metrics(R, m, c, par)
            if "error" in s:
                cells.append("")
                continue
            cells.append(f"{s['rho_B']:+.2f} / {s['mono5']:.2f} / {s['returns']} / {s['flips_mean']:.1f}, "
                         f"{s['flips_max']} / {s['iou_min']:.2f} / {s['jump']:.2f}")
        if any(cells):
            out.append(f"| {m} | " + " | ".join(cells) + " |")
out.append("\n### defects and run time (all runs of a method and map)\n")
out.append("| method | map | runs | timeouts | max area error | max overlap | runs with holes | invalid | deterministic | "
           "median / max time (s) |")
out.append("|---|---|---|---|---|---|---|---|---|---|")
for m in METHODS:
    for c in CASES:
        R = load(m, c)
        if R is None:
            continue
        q = quality(R)
        out.append(f"| {m} | {c} | {q['runs']} | {q['timeouts']} | {q['err_max']:.1e} | {q['overlap_max']:.1e} | "
                   f"{q['holes']} | {q['invalid']} | {determinism(R)} | {q['time_median']:.1f} / {q['time_max']:.1f} |")
out.append("\n### default run (stickiness 1, strength 0.3, coast_weight 30, release 0.05)\n")
out.append("| method | map | borders (km) | coast (km) | compactness | displacement | lost / gained pairs | "
           "120-degree deviation |")
out.append("|---|---|---|---|---|---|---|---|")
for m in METHODS:
    for c in CASES:
        R = load(m, c)
        if R is None or ("sweep", "stickiness", 1.0) not in R:
            continue
        d = R[("sweep", "stickiness", 1.0)][0]
        if "error" in d:
            continue
        out.append(f"| {m} | {c} | {d['borders']/1e3:,.0f} | {d['coast']/1e3:,.0f} | {d['comp']:.3f} | {d['disp']:.3f} | "
                   f"{d['lost']} / {d['gained']} | {d.get('int_dev', np.nan):.1f} |")
txt = "\n".join(out)
open(lib2.H + "/data/summary_tables.md", "w").write(txt)
print(txt)
