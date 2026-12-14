"""Log against ratio input on the test shapes and degenerate inputs. uv run python run_inputs_shapes.py"""

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import gcomp
from run_delivered import FIT, draw, note
from run_synth import degenerate, overlap, synthetic

warnings.filterwarnings("ignore")
VARIANTS = {"plain": dict(off=True), "fit, log input": FIT, "fit, ratio input": dict(FIT, inputs="ratio")}

todo = synthetic() + degenerate()
for grid in (256, 512):
    fig, axes = plt.subplots(len(todo), 4, figsize=(13, 3.2 * len(todo)), constrained_layout=True)
    for row, (title, geoms, values) in enumerate(todo):
        draw(axes[row, 0], geoms, f"{title}\ninput")
        for col, (label, kw) in enumerate(VARIANTS.items(), 1):
            cart, info = gcomp.morph(geoms, values, grid=grid, n_iter=2000, **kw)
            out = list(cart.get_geometry())
            r = dict(status=cart.status.name.lower(), max=float(cart.get_errors().max_error_pct),
                     invalid=sum(not g.is_valid for g in out))
            print(f"{title} | {grid} | {label} | {note(r)}, {cart.niterations} it, overlap {overlap(out):.2g}%", flush=True)
            draw(axes[row, col], out, f"{label}\n{note(r)}")
    fig.savefig(f"inputs_shapes_{grid}.png", dpi=90)
