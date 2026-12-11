"""Run every method on every test case, unrotated and rotated; save outputs and measurements."""
import pickle, sys, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
from spherelib import *
from cases import load

ROT = rotation(40, 50, 10)  # an arbitrary rotation of the input for the invariance test

def run(method, regs, values, grid=256):
    """Returns (output regions in the frame of regs, seconds, iterations, status, axis clearance)."""
    clear = None
    if method in ("M0", "M0fix"):
        out, sec, it, st = morph(regions_to_geoms(regs), values, grid, pole_fix=method == "M0fix")
        return regions_from_plane(out), sec, it, st, clear
    if method == "M1":
        t0 = time.perf_counter()
        a, clear = choose_axis(regs)
        Qa = rotation_to_north(a)
        t_axis = time.perf_counter() - t0
        out, sec, it, st = morph(regions_to_geoms(rotate_regions(regs, Qa)), values, grid, pole_fix=True)
        return rotate_regions(regions_from_plane(out), Qa.T), sec + t_axis, it, st, clear
    if method.startswith("M2"):
        b = LatLonBackend(grid)
        out, sec, it, st = morph(latlon_geoms(regs), values, grid, backend=b)
        return regions_from_plane(out), sec, it, st, clear
    raise ValueError(method)

if __name__ == "__main__":
    case = sys.argv[1]
    methods = sys.argv[2].split(",") if len(sys.argv) > 2 else ["M0", "M0fix", "M1", "M2"]
    grid = int(sys.argv[3]) if len(sys.argv) > 3 else 256
    regs, values, names = load(case)
    res = {}
    for m in methods:
        out, sec, it, st, clear = run(m, regs, values, grid)
        ev = evaluate(regs, out, values)
        outr, secr, itr, str_, _ = run(m, rotate_regions(regs, ROT), values, grid)
        outr = rotate_regions(outr, ROT.T)
        evr = evaluate(regs, outr, values)
        iou = iou_change(ev["planes"], evr["planes"])
        shift_mean, shift_max = boundary_shift(out, outr)
        res[m] = dict(out=out, sec=sec, it=it, status=st, clear=clear, ev=ev, out_rot=outr, ev_rot=evr, iou=iou,
                      sec_rot=secr, shift_mean=shift_mean, shift_max=shift_max)
        e, p = ev["err_pct"], ev["polar"]
        if not p.any():  # control case: no polar region
            p = np.zeros_like(p); p[np.argmax(e)] = True  # placeholder so that the line prints
        print(f"{case} {m} g{grid}: {st} it={it} {sec:.1f}s | polar mean {e[p].mean():.3g} max {e[p].max():.3g} | "
              f"other mean {e[~p].mean():.3g} med {np.median(e[~p]):.3g} max {e[~p].max():.3g} | compactness loss polar max "
              f"{ev['compact'][p].max():.3g} other median {np.median(ev['compact'][~p]):.3g} max {ev['compact'][~p].max():.3g} | invalid {ev['invalid']} overlap "
              f"{ev['overlap_pct']:.3g}% | rot: shift median {np.median(shift_mean):.3g} km, max {shift_max.max():.3g} km, polar mean err "
              f"{evr['err_pct'][p].mean():.3g} ({secr:.1f}s)", flush=True)
    pickle.dump(dict(case=case, regs=regs, values=values, names=names, res=res, grid=grid),
                open(f"out/{case}_g{grid}.pkl", "wb"))
