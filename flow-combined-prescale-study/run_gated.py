import sys, pickle, time
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M
import bench as b
from gated import combined_morph
from fast_rigid import flow_prescale
from carto_flow.flow_cartogram import MorphOptions, morph_geometries

def shapes(C, geoms):
    out = {}
    for name, regions, part in C["shapes"]:
        a = M.shape_of(C["geoms"], regions, part); x = M.shape_of(geoms, regions, part)
        x = shapely.union_all([p for p in shapely.get_parts(x) if p.geom_type in ("Polygon", "MultiPolygon")])
        out[name[:12]] = round(float(M.iou_similarity(M.normalize(a), M.normalize(x))), 2) if x.area > 0 else 0
    return out

which, variants = sys.argv[1], sys.argv[2].split(",")
res = {}
for C in b.load(which):
    g, v, comps = list(C["geoms"]), C["values"], C["comps"]
    L = np.sqrt(sum(x.area for x in g))
    dg = [shapely.segmentize(x, 0.0025 * L) for x in g]
    td = v.sum() / sum(x.area for x in dg)
    morph_geometries(dg, v, options=MorphOptions(show_progress=False, n_iter=2))
    for name in variants:
        t0 = time.perf_counter()
        if name in ("plain", "two-stage"):
            src = dg if name == "plain" else flow_prescale(dg, v, comps, reach=0.04).geometries
            c = morph_geometries(src, v, target_density=td, options=MorphOptions(show_progress=False))
            out = list(c.get_geometry()); e = c.get_errors()
            info = dict(iterations=c.niterations, max_err=e.max_error_pct, mean_err=e.mean_error_pct, converged=c.status.name == "CONVERGED")
        else:
            kw = dict(ell=float(name.split()[1]), push="push" in name, every=3, tau=float(name.split()[-1]), n_iter=700)
            out, info = combined_morph(g, v, comps, **kw)
        secs = time.perf_counter() - t0
        ov = M.overlap(out)
        if "alpha" in info: print("        lowest scaling shares", np.sort(info["alpha"])[:5], " groups at full share:", int((info["alpha"] > 0.95).sum()), "of", len(info["alpha"]))
        sh = shapes(C, out) if C["shapes"] else {}
        print(f"{C['case']:6s} {name:20s} {secs:6.1f} s  it {info['iterations']} conv {info['converged']}  err max {info['max_err']:.3g} mean {info['mean_err']:.3g}  overlap {100*ov[0]:.3g}% ({ov[1]})  invalid {sum(not x.is_valid for x in out)}", flush=True)
        if sh: print("        shape IoU", sh, flush=True)
        res[C["case"], name] = out
        pickle.dump(res, open(f"gated_{which.replace(',', '_')}.pkl", "wb"))
