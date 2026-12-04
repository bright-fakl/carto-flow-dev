"""Print the result table from data/logs/*.log."""
import glob, json
rows = {}
for f in sorted(glob.glob(str(__import__("pathlib").Path(__file__).parent / "data/logs/*.log"))):
    for l in open(f):
        if l.startswith("{"):
            d = json.loads(l)
            rows[(d["case"], d["variant"])] = d
for (c, v), d in rows.items():
    t = "-" if d["seconds"] != d["seconds"] else f"{d['seconds']:.0f}"
    print(f"{c:13s} {v:16s} t={t:>4s} ipq {d['ipq_mean']:.2f}/{d['ipq_min']:.2f}({d['ipq_min_name']}) err {d['area_err_max']:.4f} "
          f"ov {d['overlap_frac']:.0e} holes {d['holes']} lost {','.join(d['lost'])} | gained {','.join(d['gained'])}")
