from analyze import *
for case in ("sa", "us", "eu"):
    g0, tol, pl0 = lib.start_info(case); nm = names[case]
    print(case, "start comp", None)
    for tag, par, vals in (("split", "allow_split", (False, True)), ("cutarm", "cut", (True, False))):
        for k in (1.0, 0.5, 0.0):
            out = []
            for v in vals:
                m, g = get(case, tag, stickiness=k, **{par: v})
                lost = sorted(f"{nm[a][:4]}-{nm[b][:4]}" for a, b in m["lostp"])
                gained = sorted(f"{nm[a][:4]}-{nm[b][:4]}" for a, b in m["gainedp"])
                out.append(f"{par}={v}: B{m['borders']/1e3:.1f} C{m['coast']/1e3:.1f} comp{m['comp']:.3f} lost{len(lost)} gain{len(gained)} {lost if len(lost)<8 else ''}")
            print(f"  k={k}: " + " | ".join(out))
