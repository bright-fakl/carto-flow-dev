import bench as b
import fast_rigid, fast_fixed
for C in b.load("all"):
    out = {}
    for label, mod, kw in (("current", fast_rigid, dict(reach=0.04)), ("fixed", fast_fixed, dict(reach=0.04)),
                           ("fixed, reused trees", fast_fixed, dict(reach=0.04, static=True)),
                           ("fixed, coarser points", fast_fixed, dict(reach=0.04, spacing_div=4))):
        b.flow_prescale = mod.flow_prescale
        try:
            row, pre, end = b.run(C, "rigid", kw)
        except RuntimeError as e:
            print(f"{C['case']:6s} {label:22s} FAILED {e}", flush=True); continue
        out[label] = pre
        print(f"{C['case']:6s} {label:22s} {row['secs']:.2f} s ov {row['ov']:.2g}%/{row['end_ov']:.2g}% max err {row['max_err']:.3g} diff from current {b.diff(out['current'], pre):.2g}%", flush=True)
