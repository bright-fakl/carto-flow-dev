---
title: component_scaling replaces MorphOptions.prescale_components
description: API break for 3.0.0 with unchanged results. component_scaling takes "none", "prescale" or None (unset). Check the names, the error for the old attribute and the migration notes.
kind: pr
pr: 282
url: https://github.com/bright-fakl/carto-flow/pull/282
related: flow-combined-prescale-study
topic: flow
project: carto-flow
branch: feat/component-scaling-option
base: main
date: 2026-12-13 20:52
before: main @ bf760b9
after: feat/component-scaling-option @ 84db23f
inputs: US states and world countries (bundled), plane and sphere, with point landmarks, displacement coordinates and a Voronoi pre-morph
---

## Change

- `MorphOptions(prescale_components=True)` becomes `MorphOptions(component_scaling="prescale")`.
  `component_scaling` is `"none"`, `"prescale"` or `None` (the default: unset). A Voronoi pre-morph with
  `prescale_components` fills in `"prescale"` only where it is unset.
- Passing the old name to the constructor or `copy_with` fails; assigning it raises `AttributeError` with the new name.
- `VoronoiOptions.prescale_components` keeps its name.
- Migration guide, changelog, explanations, how-to and docstrings are updated.

No figures, because no result changes.

## Verification

- Results with pre-scaling on, compared between main and this branch: largest coordinate difference 2.9e-8, the size of
  the run-to-run noise of the parallel kernels.
- Test suite: 2846 passed, 2 skipped, 4 xfailed. pre-commit and mypy pass.
