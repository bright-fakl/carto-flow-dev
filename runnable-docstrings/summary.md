---
title: Runnable docstring examples
description: The examples in the docstrings run with pytest --doctest-modules.
kind: pr
pr: 343
url: https://github.com/bright-fakl/carto-flow/pull/343
topic: documentation
project: carto-flow
branch: docs/runnable-docstrings
base: main
date: 2026-12-19
before: 115 of 146 examples outside proportional_cartogram fail
after: all 146 pass
inputs: docstrings of src/carto_flow
---

```bash
pytest --doctest-modules src/carto_flow
```

No figures: no library code changes.

## Errors in the documentation

| documented | correct |
| --- | --- |
| `from carto_flow import create_voronoi_cartogram` | `from carto_flow.voronoi_cartogram import ...` |
| `from carto_flow.grid import Grid` | `from carto_flow.flow_cartogram.grid import Grid` |
| `MorphOptions(save_history=True)` | `MorphOptions(snapshot_every=1)` |
| `MorphOptions.preset_quality()` | `MorphOptions.preset_high_quality()` |
| `opts.with_options(dt=0.1)` | `opts.copy_with(dt=0.1)` |
| `plot_convergence(cartogram.snapshots)` | `plot_convergence(cartogram)` |
| grid shape `(64, 51)` | `(51, 64)`: rows, columns |

## How an example gets its data

An example states only what it is about. The root `conftest.py` makes the names it starts from, for example:

```python
>>> df = comparison.to_dataframe()                     # comparison: made by conftest.py
>>> _ = df.nlargest(5, 'displacement')                 # _ = : the value is not part of the example
>>> save_animation(anim, "morph.gif")  # doctest: +SKIP
```

A CI job, `docstring-examples`, runs them on Python 3.12. The nine failing examples of `proportional_cartogram` are fixed
in PR 342, so the job fails until PR 342 is on main.
