"""Markdown tables of the measurements from the saved runs."""
import pickle, sys
import numpy as np
from spherelib import unwrap_ring

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
NAME = {"M0": "M0 current", "M0fix": "M0fix", "M1": "(a) M1", "M2": "(b) M2"}

def f(x, d=3):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}g}"

def winding(reg):
    return tuple(unwrap_ring(p[0])[2] for p in reg)

print("| case | grid | method | status | iter. | s | polar mean % | polar max % | other mean % | other max % | "
      "compactness loss polar max | others median / max | invalid | overlap % | rotation shift median / max km | M1 clearance |")
print("|" + "---|" * 16)
specials = []
for case, grid in (("T1", 256), ("T1", 512), ("T2", 256), ("T3", 256), ("T0", 256)):
    d = pickle.load(open(f"{OUT}/{case}_g{grid}.pkl", "rb"))
    names = d["names"]
    for m, r in d["res"].items():
        ev = r["ev"]; e = ev["err_pct"]; p = ev["polar"]; c = ev["compact"]
        pm = e[p].mean() if p.any() else None; px = e[p].max() if p.any() else None
        cp = c[p].max() if p.any() else None
        clear = f"{r['clear']:.0f} deg" if r["clear"] else ("none (fallback)" if r["clear"] == 0.0 else "")
        print(f"| {case} | {grid} | {NAME[m]} | {r['status']} | {r['it']} | {r['sec']:.1f} | {f(pm)} | {f(px)} | "
              f"{f(e[~p].mean())} | {f(e[~p].max())} | {f(cp)} | {np.median(c[~p]):.2f} / {c[~p].max():.2f} | "
              f"{ev['invalid']} | {max(ev['overlap_pct'], 0):.1g} | {np.median(r['shift_mean']):.3g} / {r['shift_max'].max():.3g} | {clear} |")
        for nm in ("Antarctica", "Greenland", "north cap", "south cap"):
            if nm in names and grid == 256:
                i = names.index(nm)
                specials.append((case, nm, NAME[m], e[i], c[i], winding(d["regs"][i]), winding(r["out"][i]), r["ev_rot"]["err_pct"][i]))
print()
print("| case | region | method | area error % | compactness loss | winding in -> out | error % with rotated input |")
print("|---|---|---|---|---|---|---|")
for case, nm, m, e, c, wi, wo, er in specials:
    w = lambda t: ",".join(str(x) for x in t if x) or "0"
    print(f"| {case} | {nm} | {m} | {f(e)} | {f(c)} | {w(wi)} -> {w(wo)} | {f(er)} |")
print()
rows = pickle.load(open(f"{OUT}/equator.pkl", "rb"))
print("| iterations allowed | input | method | status | iter. | s | Antarctica % | Greenland % | mean % |")
print("|---|---|---|---|---|---|---|---|---|")
for n, fr, m, st, it, sec, ea, eg, em, ca, cg in rows:
    print(f"| {n} | {fr} | {NAME[m]} | {st} | {it} | {sec:.1f} | {f(ea)} | {f(eg)} | {f(em)} |")
