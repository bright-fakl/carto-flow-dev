---
title: premorph in Voronoi cartograms on the sphere
description: premorph= works with projection="sphere"; SphereBackend gets generator_anchor
kind: pr
pr: 356
url: https://github.com/bright-fakl/carto-flow/pull/356
topic: sphere
project: carto-flow
branch: feat/sphere-voronoi-premorph
base: main
date: 2026-12-20
before: 9423c36
after: 77d4583
inputs: world continents, world countries, Pacific countries across longitude 180, US states, 432 congressional districts; population weights
---

## What changed

`create_voronoi_cartogram` accepts `premorph=` on the sphere. The flow cartogram runs on the sphere and the cells start from the morphed regions.

```python
result = create_voronoi_cartogram(continents, weights="pop_est", projection="sphere", premorph=True)
result.premorph  # the flow cartogram on the sphere
```

`SphereBackend.generator_anchor` holds the generators near their starting positions (`None`: 0.25 with `premorph`, else 0), as `RasterBackend.generator_anchor` does. `VoronoiOptions.prescale_components` works through the morph. Results without `premorph` are unchanged.

## Figures

Each shows the input outline, the sphere result without premorph and with `premorph=True`. The grey line in the results is the input outline.

![World continents](continents.png)

![Pacific countries, across longitude 180](pacific.png)

![World countries without Antarctica](countries.png)

![US states](us.png)

## Area error, mean / max

| Data | without | premorph |
|---|---|---|
| 6 continents | 118 % / 666 % | 0.12 % / 0.20 % |
| 17 Pacific countries | 47 % / 144 % | 0.25 % / 1.7 % |
| 49 US states | 0.05 % / 0.23 % | 0.04 % / 0.18 % |
| 432 congressional districts | 0.020 % / 0.21 % | 0.021 % / 0.23 % |
| 176 countries (no Antarctica) | 1.9 % / 251 % | 2.8 % / 409 % |
| all 177 countries | 5.3 % / 554 % | 178 % / 23282 % |

## Convergence of the morph

A premorph whose flow cartogram does not converge warns, with the status and the remedies. With 400 iterations (the
default of `premorph=True`) the morph converges for 17 Pacific countries (92 iterations), and does not for 175
countries without Antarctica; with 1500 iterations it converges after 1096 and the Voronoi mean error falls from
2.3 % to 0.5 %. With `prescale_components` it converges in 86 to 390 iterations for the three selections below.

## Component scaling in the morph

`premorph=MorphOptions(component_scaling="flow")` sizes separate landmasses during the morph. Mean / max area error,
with otherwise the settings of `premorph=True`:

| Data | `premorph=True` | `"prescale"` | `"flow"` |
|---|---|---|---|
| 17 Pacific countries | 5.8 % / 60 % | 3.9 % / 30 % | 0.59 % / 4.8 % |
| 175 countries (without Antarctica and the French territory) | 2.3 % / 160 % | 2.7 % / 137 % | 0.17 % / 3.0 % |
| 176 countries (with Antarctica) | 0.79 % / 25 % | 1.0 % / 52 % | 9.9 % / 866 % |
| all 177 countries | 178 % / 23280 % | 18 % / 2027 % | 4.0 % / 630 % |

The Pacific and country selections differ from those of the tables above.

## Anchor

| Data, premorph | anchor 0 | anchor 0.25 |
|---|---|---|
| Pacific countries | 2.3 % / 14 % | 0.25 % / 1.7 % |
| 176 countries | 5.8 % / 538 % | 2.8 % / 409 % |
| US states | 0.08 % / 0.23 % | 0.04 % / 0.18 % |

## Limits

- A cell that shares no boundary with others has the area of its morphed region, and the flow cartogram does not
  shrink a region to far below a grid cell. The large error for all 177 countries comes from the French Southern and
  Antarctic Lands (population 140).
- The morph grid covers the whole earth: for regional data pass `MorphOptions(grid=1024)`.
- With 176 weighted countries many cells still lie away from their morphed regions.
- A region collapsed to a point is not accepted on the sphere (already so before).
