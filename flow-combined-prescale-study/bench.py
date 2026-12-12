import sys, pickle, json, time
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M
import synthetic as Sy
from fast_rigid import flow_prescale
from fast_blend import blend_prescale
from carto_flow.flow_cartogram import MorphOptions, morph_geometries

def load(which):
    cs = []
    for n in ("us", "world"):
        C = M.load_case(n); cs.append(C)
    for i, (t, g, v) in enumerate(Sy.cases()):
        cs.append(dict(case=f"syn{i}", geoms=g, values=v, comps=Sy.compute_connected_components(g)[1], shapes=[]))
    return [c for c in cs if which == "all" or c["case"] in which.split(",")]

def run(C, kind, kw, morph=True):
    g, v, comps = C["geoms"], C["values"], C["comps"]
    td = v.sum() / sum(x.area for x in g)
    if kind == "rigid":
        r = flow_prescale(g, v, comps, **kw); pre, secs, extra = r.geometries, r.seconds, dict(substeps=r.n_substeps)
    else:
        pre, ratio, secs = blend_prescale(g, v, comps, push=True, **kw); extra = {}
    ov = M.overlap(pre)
    row = dict(case=C["case"], secs=secs, ov=100 * ov[0], pairs=ov[1], invalid=sum(not x.is_valid for x in pre), **extra)
    if morph:
        c = morph_geometries(pre, v, target_density=td, options=MorphOptions(show_progress=False))
        end = list(c.get_geometry()); e = c.get_errors()
        row.update(end_ov=100 * M.overlap(end)[0], max_err=float(e.max_error_pct), mean_err=float(e.mean_error_pct), it=c.niterations, status=c.status.name)
    else:
        end = None
    return row, pre, end

def diff(a, b):  # area of the symmetric difference, as a fraction of the total area
    a = [shapely.make_valid(x) for x in a]; b = [shapely.make_valid(x) for x in b]
    return 100 * sum(x.symmetric_difference(y).area for x, y in zip(a, b)) / sum(x.area for x in a)

CONFIGS = {
    "rigid": [("baseline", {}), ("+reach", dict(reach=0.04)), ("+static trees", dict(reach=0.04, static=True)),
              ("+half steps", dict(reach=0.04, static=True, n_steps=15)),
              ("+16 threads", dict(reach=0.04, static=True, n_steps=15, workers=-1))],
    "blend": [("baseline", {}), ("cut 30", dict(cut=30, unique=True)), ("cut 60", dict(cut=60, unique=True)),
              ("cut 30, 30 steps", dict(cut=30, unique=True, n_steps=30)), ("cut 30, 80 steps", dict(cut=30, unique=True, n_steps=80))],
}
if __name__ == "__main__":
    kind, which = sys.argv[1], sys.argv[2]
    base_kw = dict(ell=0.01) if kind == "blend" else {}
    cases = load(which)
    keep = {}
    for C in cases:
        ref = None
        run(C, "rigid", dict(n_steps=2), morph=False)
        for label, kw in CONFIGS[kind]:
            try:
                row, pre, end = run(C, kind, {**base_kw, **kw})
            except RuntimeError as ex:
                print(f"{C['case']:6s} {label:16s} FAILED: {ex}", flush=True); continue
            ref = ref or pre
            row["diff"] = diff(ref, pre) if len(shapely.get_coordinates(np.array(ref, dtype=object))) else 0
            keep[C["case"], label] = dict(pre=pre, end=end, row=row)
            print(f"{C['case']:6s} {label:16s} {row['secs']:6.2f} s  ov {row['ov']:.2g}%/{row['end_ov']:.2g}%  inv {row['invalid']}  err {row['max_err']:.3g}/{row['mean_err']:.3g}  it {row['it']} {row['status'][:4]}  diff {row['diff']:.3g}%" + (f"  sub {row['substeps']}" if 'substeps' in row else ""), flush=True)
            pickle.dump(keep, open(f"bench_{kind}_{which.replace(',', '_')}.pkl", "wb"))
