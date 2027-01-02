---
title: "Compaction: coast_pull from 0 to 1, flow results compacted to their target areas"
description: compact_coverage replaces coast_weight with coast_pull and takes target areas from a flow cartogram result; main next to the PR on US states, South America, Europe and the world, and how far flow results are from their targets.
kind: pr
pr: 550
url: https://github.com/bright-fakl/carto-flow/pull/550
topic: compaction
project: carto-flow
branch: feat/compaction-coast-pull
base: main
date: 2027-01-01
related: compaction-coast-pull, compaction-gradual-areas
---
## Changes

- `coast_pull`, at least 0 and less than 1, default 0.6, replaces `coast_weight` (default 30). The weight is `2 * pi**2 * c / (1 - c)`, which is 29.6 at the default. All parameters after `strength` are keyword-only.
- A flow cartogram result passed without `target_areas` is compacted to areas proportional to its value column, not the areas it reached.

Two test cases: area preservation (the input compacted) and a flow cartogram of population (`component_scaling="prescale"`) compacted with the original targets. "main with target_areas" and "PR compact(flow)" ask for the same areas, so they differ only by the weight, 30 against 29.6.

## What coast_pull means

Share of the amplitude of a coastal wave that survives at `strength=1`, on a round region with n waves around its outline:

| n | c=0.3 | c=0.6 | c=0.85 |
|---|---|---|---|
| 2 | 0.72 | 0.90 | 0.96 |
| 3 | 0.50 | 0.77 | 0.92 |
| 4 | 0.34 | 0.64 | 0.86 |
| 6 | 0.18 | 0.43 | 0.73 |

The value is close to the share kept at n=4, a bulge about 0.4 times as wide as the region. A bulge as wide as the region (n=2) keeps much more than c. The documentation says "a coastal bulge about half as wide as the region".

## How far flow results are from their targets

T is the target area and A the area the flow reached; the factor is max(T/A, A/T). "Moved" is sum|T - A| / 2 / total area. The warning for a change above 1.5 fired in no case.

| Map | Regions | Max factor | 95th percentile | Above 1.1 | Above 1.5 | Moved |
|---|---|---|---|---|---|---|
| US states | 51 | 1.066 | 1.021 | 0 | 0 | 0.20 % |
| South America | 13 | 1.061 | 1.046 | 0 | 0 | 0.41 % |
| Europe | 39 | 1.068 | 1.051 | 0 | 0 | 0.14 % |
| World, equal-area plane | 177 | 1.103 | 1.072 | 1 | 0 | 1.19 % |
| World, sphere | 177 | 1.096 | 1.064 | 0 | 0 | 1.19 % |

Worst regions, with their share of the map area: Wyoming 1.066 (0.16 %), Bolivia 1.061 (2.5 %), Montenegro 1.068 (0.09 %), Suriname 1.103 (0.007 %), N. Cyprus 1.096 (0.005 %). All flow runs converged; a run that stalls far from its targets was not tested.

Below, the four worst regions of each map: black is the flow result, red the PR compaction at the defaults. The differences in shape come mostly from the compaction itself; no region looks distorted by the area correction.

![Worst regions of each flow result](flow-worst-regions.png)

## Main against the PR

Symmetric difference of each region between main and the PR, as a share of its area on main. For the flow case the comparison is with main with `target_areas`.

| Map | strength | Area preservation: median / max | Flow: median / max |
|---|---|---|---|
| US | 0.3 | 0.04 % / 0.6 % (Alaska) | 0.16 % / 1.1 % (Alaska) |
| US | 1 | 10.6 % / 162 % (District of Columbia) | 2.2 % / 37 % (Virginia) |
| South America | 0.3 | 0.24 % / 1.3 % | 0.36 % / 1.0 % |
| South America | 1 | 0.07 % / 0.7 % | 6.3 % / 18 % (Chile) |
| Europe | 0.3 | 0.07 % / 0.9 % | 0.38 % / 1.5 % |
| Europe | 1 | 1.2 % / 19 % (Norway) | 3.0 % / 122 % (Moldova) |
| World, plane | 0.3 | 0.63 % / 5.1 % (W. Sahara) | 1.4 % / 33 % (W. Sahara) |
| World, sphere | 0.3 | 0.13 % / 1.6 % | 0.36 % / 30 % (Mongolia) |

Some maps differ visibly, mostly at `strength=1`. The result there is very sensitive to the weight: on main, Europe flow at `coast_weight=30` and at `29.999999999999996` differ by the same 122 % for Moldova. No result has invalid or empty regions, and area errors are as on main (below 0.06 % on the sphere, below 0.0001 % on the plane). The world was run at `strength=0.3` only.

## US states

Main keeps the reached areas for `compact_coverage(flow)`; the PR does not.

![US states, strength 0.3](us-main-pr-s03.png)

![US states, strength 1](us-main-pr-s1.png)

## coast_pull on US states

Area preservation:

![coast_pull values, area preservation](us-coast-pull-area.png)

Flow cartogram:

![coast_pull values, flow cartogram](us-coast-pull-flow.png)

## South America

![South America, strength 0.3](sa-main-pr-s03.png)

![South America, strength 1](sa-main-pr-s1.png)

## Europe

![Europe, strength 0.3](europe-main-pr-s03.png)

![Europe, strength 1](europe-main-pr-s1.png)

## World

Equal-area plane:

![World, plane](world-main-pr-s03.png)

Sphere, drawn in the same projection:

![World, sphere](sphere-main-pr-s03.png)

## Open points

- The flow example of the compaction how-to (census state populations) now warns that the compaction stopped early; main does not. Areas are still met.
- On the sphere, a flow result with a zero value keeps the reached areas and warns, because the sphere supports no zero target.
