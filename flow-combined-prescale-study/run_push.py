import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M
import synthetic as Sy
from blend_land import blend_prescale
from prescale_flow import flow_prescale
from carto_flow.flow_cartogram import MorphOptions, morph_geometries

ELLS = (0.005, 0.02, 0.08)
res = {}
def shape_scores(C, geoms):
    out = {}
    for name, regions, part in C["shapes"]:
        a = M.shape_of(C["geoms"], regions, part); b = M.shape_of(geoms, regions, part)
        b = shapely.union_all([x for x in shapely.get_parts(b) if x.geom_type in ("Polygon", "MultiPolygon")])
        out[name] = M.iou_similarity(M.normalize(a), M.normalize(b)) if b.area > 0 else 0
    return out

cases = [M.load_case("us"), M.load_case("world")]
for t, g, v in Sy.cases():
    _, comps = Sy.compute_connected_components(g)
    cases.append(dict(case=t[:28], geoms=g, values=v, comps=comps, shapes=[]))
for C in cases:
    g, v, comps = C["geoms"], C["values"], C["comps"]
    td = v.sum() / sum(x.area for x in g)
    variants = [(f"push l={l}", l) for l in (0.005, 0.01, 0.02)]
    for label, ell in variants:
        if ell is None:
            r = flow_prescale(g, v, comps); pre, secs, ratio = r.geometries, r.seconds, (r.scale / r.target_scale) ** 2
        else:
            info = {}; pre, ratio, secs = blend_prescale(g, v, comps, ell=ell, push=True, info=info); print(f"     push {info['push_seconds']:.2f} s")
        c = morph_geometries(pre, v, target_density=td, options=MorphOptions(show_progress=False))
        end = list(c.get_geometry()); e = c.get_errors()
        inval = sum(not x.is_valid for x in pre)
        ov0, ov1 = M.overlap(pre), M.overlap(end)
        sc = shape_scores(C, pre) if C["shapes"] else {}
        sc_end = shape_scores(C, end) if C["shapes"] else {}
        big = np.argsort([-sum(g[i].area for i in idx) for idx in comps])
        print(f"{C['case']} | {label}: {secs:.1f} s, invalid {inval}, overlap pre {100*ov0[0]:.3g}% ({ov0[1]}) end {100*ov1[0]:.3g}% ({ov1[1]}), "
              f"area/target of largest groups {np.round(ratio[big][:4], 2)}, morph {c.niterations} it {c.status.name} max err {e.max_error_pct:.3g} mean {e.mean_error_pct:.3g}", flush=True)
        if sc:
            print("     IoU after pre:", {k[:14]: round(float(x), 2) for k, x in sc.items()})
            print("     IoU at end:   ", {k[:14]: round(float(x), 2) for k, x in sc_end.items()})
        res[C["case"], label] = dict(pre=pre, end=end)
        pickle.dump(res, open("res_push.pkl", "wb"))
