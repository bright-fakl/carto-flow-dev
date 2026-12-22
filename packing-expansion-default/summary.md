---
pr: 395
kind: pr
title: "Default the packing expansion to None"
description: A default packing run of the world on the sphere no longer warns that expansion has no effect. A number above 0 that cannot be applied still warns. Results are unchanged.
url: https://github.com/bright-fakl/carto-flow/pull/395
topic: symbol
project: carto-flow
branch: fix/packing-expansion-default
base: main
date: 2026-12-22
before: origin/main @ c15b4da
after: fix/packing-expansion-default @ 522caa3
inputs: US states (census population), Europe, Africa on the sphere and the world on the sphere (Natural Earth, population); all bundled.
---

## What changes

`PackingLayoutOptions.expansion` defaults to `None` instead of 1.0. `None` is full expansion. With
`projection="sphere"`, if the symbols do not lie within a hemisphere, expansion cannot be applied and `None` skips it
without a warning. An explicit number above 0 still warns there. `PackingLayout.centroid` keeps its default of 0.

## Warning

The warning is "projection='sphere': expansion has no effect, because the symbols do not lie within a hemisphere".
World on the sphere:

| Layout | Before | After |
|---|---|---|
| `PackingLayout()` | warns | no warning |
| `PackingLayout(expansion=1.0)` | warns | warns |
| `PackingLayout(expansion=0.5)` | warns | warns |
| `PackingLayout(expansion=0)` | no warning | no warning |
| `PackingLayout.centroid()` | no warning | no warning |

The other three inputs give no warning before or after.

## Results

The symbol positions and sizes are bit-identical before and after in all 20 runs: the five layouts above on the four
inputs. No figure is included for this reason.
