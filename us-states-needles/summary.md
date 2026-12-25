---
title: Two needles removed from the bundled US states
description: Tennessee and North Carolina had borders less than 1 m wide and more than 30 km long, taken over from Natural Earth 1:110m; the neighbors now share those borders
kind: pr
pr: 459
url: https://github.com/bright-fakl/carto-flow/pull/459
issue: 453
topic: data
project: carto-flow
branch: fix/data-needle-spikes
base: main
date: 2026-12-24
before: main @ 55453b8 (with PR 454)
after: fix/data-needle-spikes @ cb4b629
inputs: bundled US states; values are 2020 population; the other bundled polygon datasets for the scan
related: compact-empty-region-pr
---

```python
from carto_flow import compact_coverage
from carto_flow.data import load_us_states

result = compact_coverage(load_us_states(), 0.3).to_geodataframe()
```

## The needles

| region | between | length | largest width | area change |
|---|---|---|---|---|
| Tennessee | Kentucky and Virginia | 32 km | 0.14 m | -2,500 m2 |
| North Carolina | Tennessee and Virginia | 35 km | 0.22 m | -20,700 m2 |
| Virginia (the other side of both) | | | | +23,200 m2 |

Tennessee loses 4 vertices, North Carolina 2, and 3 Virginia vertices move by at most 0.3 m. All other coordinates are
unchanged. The edit is `repair_us_states.py`.

The needles are in the source. The bundled vertices agree with the current Natural Earth 1:110m admin-1 download
(`naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_1_states_provinces.zip`) to within 5e-7 degrees, and that file
has both needles. Natural Earth 1:50m and 1:10m have none. No script in the repository builds this dataset.

A needle is too thin to show on a map drawn to scale. The lower panels stretch the width across the needle by tens of
thousands of times and keep the length: before, the needle is the wedge of Tennessee (first figure) or North Carolina
(second figure) between its two neighbors; after, the neighbors meet. The upright lines at both ends are the other
borders leaving the needle, made steep by the stretch.

![](needle_tennessee.png)

![](needle_north_carolina.png)

## Scan of the bundled polygon datasets

`scan_datasets.py` reports these. Needle: a ring that comes within 1 m of itself over 100 m or more.

| dataset | needles | overlaps | mismatched borders | other |
|---|---|---|---|---|
| US states, old | 2 | 0 | 0 | 15 repeated consecutive vertices |
| US states, new | 0 | 0 | 0 | 15 repeated consecutive vertices |
| World | 0 | 0 | 0 (exact) | US-Mexico and Israel-Egypt: slits 0.2 to 1 m wide where a border reaches the coast; three corners under 2 m long |
| Census states, districts | 0 | 0 | 0 at 1 m | |
| Census counties | 0 | 0 | 0 at 1 m between counties | one 9 m corner 0.8 m wide in Alaska; a 0.1 m zigzag at the Florida-Georgia line |

The slits and corners are unchanged.

## Results that change

| result | change |
|---|---|
| Neighbor pairs | same 109 pairs; four shared borders 40 to 50 km shorter |
| Compaction 0.3 | median symmetric difference 4.9% of area, largest 31% (District of Columbia); control 0.6% |
| Compaction 0.8 | median 11%, largest 190% (District of Columbia); control 0.3% |
| Packing layout | median 13%; control 16% |
| Tiles layout | 9 western states take other tiles; control unchanged |
| Flow, centroid, flow-density, Voronoi, non-contiguous, dot density | negligible |
| Proportional split shapes | at most 0.6%; control unchanged |

The control is the old data with one Wyoming vertex moved by 10 cm.

| compaction | area error, largest | median compactness, old data | new data |
|---|---|---|---|
| strength 0.3 | 0.24% | 0.75 | 0.79 |
| strength 0.8 | 0.24% | 0.79 | 0.82 |

Why compaction moves by more than the control is not examined. The old data also gave Tennessee a second part of almost no
area; the new data does not.

![](compact03.png)

![](compact08.png)

![](tiles.png)

![](packing.png)
