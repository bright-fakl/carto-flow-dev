---
title: "How-to: size groups by where their members are"
description: A flow cartogram of counties dissolved to states, with a blend between an even spread and the county populations.
kind: pr
pr: 332
url: https://github.com/bright-fakl/carto-flow/pull/332
topic: nested cartograms
project: carto-flow
branch: docs/group-by-members
base: main
date: 2026-12-18
before: "A flow cartogram of states spreads each state's population evenly over its area."
after: A how-to shows the county morph dissolved to states, and the blend between the two.
inputs: The 217 counties of the nine Northeast states by population, in an equal-area projection.
---

![Four maps of the Northeast: the input, and county flow cartograms dissolved to states with county weights 0, 0.25 and 1.](maps.png)

The counties are morphed with a flow cartogram and dissolved to states. Each county is sized by `(1 − weight) × even + weight × population`, where `even` is its area share of the state population. State totals are the same at every weight.

- With weight 0 the states look like those of a state-level morph.
- With weight 0.25 the New York City area is clearly enlarged and the state outlines change little.
- With weight 1 the dense counties dominate, and upstate New York and much of Pennsylvania are squeezed.

The change is documentation only.
