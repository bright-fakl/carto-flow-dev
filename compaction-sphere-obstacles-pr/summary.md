---
title: "Compaction on the sphere: landmasses as obstacles"
description: Each landmass is compacted with the coasts of the others fixed, so landmasses no longer move onto each other
kind: pr
pr: 450
url: https://github.com/bright-fakl/carto-flow/pull/450
topic: infra
project: carto-flow
branch: feat/compaction-obstacles
base: feat/map-model-step7-compaction
date: 2026-12-24
related: map-model-step7-pr
before: landmasses separated by a narrow strait can move onto each other
after: the coasts of other landmasses are fixed obstacles
inputs: bundled world countries, synthetic straits
---

## The change

```python
compacted = compact_coverage(world, strength=0.3, projection="sphere")  # the call is unchanged
```

On the sphere the landmasses are compacted one after the other, the largest first. The coasts of the others, where they
are at that moment, are obstacles that the calculation may not cross. Stacked on PR 442.

## Figures

Input, before (PR 442) and after. Blue dashed: the input outline. Red: overlap.

![World details at strength 0.3](places-0.3.png)

![World details at strength 0.8](places-0.8.png)

![A strait of 1 km](strait.png)

## World

| | strength 0.3 | strength 0.8 |
|---|---|---|
| overlap between countries, deg², before → after | 0.045 → 0.00002 | 0.00001 → 0.00001 |
| largest area change, before → after | 1.71 % → 0.08 % | 3.10 % → 0.27 % |
| mean perimeter over that of a disk, before → after | 1.286 → 1.289 | 1.200 → 1.204 |
| run time, before → after | 31 s → 34 s | 60 s → 62 s |

Run times are single processes with 2 threads on a shared machine; two runs agreed within 1 s. Solver iterations are
about the same before and after.

Straits of 0.1, 1, 10 and 50 km at strength 0.8, one also across longitude 180: before, 0.9 to 1.4 deg² of overlap
(measured for 0.1, 1 and 10 km); after, none.

## Order of the landmasses

World, after (`order.py` adds the variants to `compaction/sphere.py`).

| variant | time 0.3 / 0.8 | largest area change | perimeter ratio |
|---|---|---|---|
| largest first (chosen) | 34 / 62 s | 0.08 / 0.27 % | 1.289 / 1.204 |
| order of the input | 37 / 76 s | 0.08 / 0.27 % | 1.289 / 1.204 |
| smallest first | 37 / 86 s | 0.08 / 0.06 % | 1.288 / 1.216 |
| second pass over all | 76 / 135 s | 0.09 / 0.43 % | 1.290 / 1.224 |
| uncompacted polygons not obstacles | 42 / 71 s | 0.42 / 1.27 % | 1.287 / 1.195 |

The times of the variants were measured with a slower version of the obstacle projection and are comparable only
roughly.

- The order makes little difference at strength 0.3. At 0.8, smallest first and a second pass give less compact shapes.
- Leaving the uncompacted polygons out gives slightly more compact shapes, but they then end up under their neighbors
  (largest area change above).

## Limits

- Not a strict guarantee: an island that finds no free place stays where its mainland moved it.
- The result depends on the order, and coasts can end up touching (Japan and Shikoku in the figure).
- A polygon that is not compacted (smaller than 1 % of its region) holds back the landmass next to it.
- Around the South Pole, a sliver of 0.0014 deg² shows in longitude and latitude. With the edges as great circles, as
  the calculation defines them, there is no overlap: the sliver comes from drawing edges straight in longitude and
  latitude.

## Run time

The obstacle code takes about 3 s of 40 s on the world. The rest is the solver that flat maps use too; no further gain
was looked for there.
