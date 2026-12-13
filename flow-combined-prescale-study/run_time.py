"""Run times, one run at a time: the library against the flow mode (delivered share), with the field's time."""

import cases
import gcomp

for case, grid in (("us", 256), ("world", 512), ("world", 1024)):
    geoms, values, _ = cases.load(case)
    gcomp.morph(geoms, values, off=True, grid=64, n_iter=5)
    for label, kw in (("library", dict(off=True)), ("flow", dict(delivered=True))):
        cart, info = gcomp.morph(geoms, values, grid=grid, n_iter=2000, **kw)
        print(f"{case:6s} {grid:5d} {label:8s} {cart.status.name.lower():9s} it {cart.niterations:5d} {info['seconds']:6.1f} s, field {info.get('field_seconds', 0):.1f} s", flush=True)
