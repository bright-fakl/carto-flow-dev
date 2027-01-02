---
title: "Compaction: keeping arms and peninsulas"
description: Should compaction also measure the coast from the input to the result? Measuring only the input coast that is no longer covered by land keeps arms and peninsulas and does not reopen bays. Prototype, figures and numbers.
kind: exploration
status: led-to
topic: compaction
project: carto-flow
url: https://github.com/bright-fakl/carto-flow/issues/542
date: 2026-12-29
related: compaction-coast-pull, compaction-design-review
closed: 2027-01-02 02:20
---
Study only; the library is unchanged. In all figures the red line is the input outline, the input is shown beside the results and a blue frame marks a zoom. "main" is the library with PR [541](https://github.com/bright-fakl/carto-flow/pull/541).

## Short answer

- **Yes, add a second coast term, but count only lost land:** the parts of the input coast that the result no longer covers with land.
- It keeps arms and peninsulas. On the test shape with an arm of width 20 the arm loses 12 % of its length instead of 74 %.
- A bay that compaction fills costs nothing under this term, because the old bay coast lies inside land. Bays and fjords behave as they do now.
- Roundness drops a little (0.01 to 0.03 on the multi-region maps).
- A higher `coast_weight` is not as good on real maps: it loses more land and usually makes shapes less round. On single arms of the test shape, `coast_weight` 300 can keep more.
- No new parameter is needed: the second term uses `coast_weight` too.

## The problem

The coast pull asks, for every point of the **result** coast, how far it is from the input coast. When a thin arm is pulled in, the new coast runs across the base of the arm, close to the arm's side walls. So the measure hardly notices that the rest of the arm is gone.

## What was compared

| name | what it adds to the pull of today |
|---|---|
| main | nothing |
| both directions | every point of the input coast is pulled toward the nearest result coast |
| both, inlets filled | the same, but inlets narrower than a few point spacings are first filled in the input |
| **lost land only** | only points of the input coast that lie **outside** the result land are pulled to the nearest result coast |
| higher `coast_weight` | nothing new; 100 or 300 instead of 30 |
| narrow land weighted | nothing new; today's pull is made up to 16 times stronger where the input land is narrow |

"Extra weight 1x" means the second term has the same weight as `coast_weight`.

## Test shapes

A round body of diameter 200 with a straight arm of length 100, default strength. Share of the arm length that is lost:

| arm width | main | lost land only | both directions | `coast_weight` 100 | `coast_weight` 300 | narrow land weighted |
|---|---|---|---|---|---|---|
| 10 | 82 % | 15 % | 15 % | 74 % | 47 % | 67 % |
| 20 | 74 % | 12 % | 12 % | 61 % | 2 % | 10 % |
| 40 | 55 % | 3 % | 3 % | 2 % | 0 % | 12 % |
| 80 | 1 % | 0 % | 0 % | 0 % | 0 % | 1 % |

![Arms of four widths](arms.png)

## Bays and fjords

"Both directions" cannot tell a filled bay from a lost tip: in both cases part of the input coast is far from the result coast. It therefore pulls bays open again.

![A shape with a narrow fjord and a wide bay](bay.png)

"Lost land only" tells them apart without any setting:

| what happened | where the old coast is now | cost |
|---|---|---|
| a bay was filled | inside land | none |
| an arm or tip was cut back | in open water | grows with the distance |

The same is true on Canada: "lost land only" fills Hudson Bay, as main does. "Both directions" keeps it open.

![Canada and Hudson Bay](canada.png)

Filling narrow inlets in the input first (at 2 spacings) stopped the fjord from being pulled open. It does not help with wide bays such as Hudson Bay by construction, and it adds a length setting. It is not needed.

## Maps

**Lost land** is the root-mean-square distance from the input coast to the result coast, counting zero where the input coast is still covered by land. **Coast distance** is the measure of the earlier pages (result coast to input coast). Both are in point spacings; lower is better. **Roundness** is 1 for a circle, taken for the largest part of each region and averaged; higher is rounder.

| map, strength | lost land: main | lost land only | `coast_weight` 100 | roundness: main | lost land only | `coast_weight` 100 |
|---|---|---|---|---|---|---|
| US states, 0.3 | 0.75 | **0.25** | 0.41 | 0.738 | 0.709 | 0.698 |
| US states, 1 | 1.47 | **0.51** | 0.94 | 0.794 | 0.778 | 0.774 |
| South America, 0.3 | 0.58 | **0.36** | 0.38 | 0.753 | 0.742 | 0.696 |
| South America, 1 | 1.22 | **0.69** | 0.75 | 0.850 | 0.834 | 0.759 |
| South America on the sphere, 0.3 | 1.45 | **0.33** | 0.87 | 0.755 | 0.741 | 0.724 |
| South America on the sphere, 1 | 3.27 | **0.67** | 2.40 | 0.854 | 0.833 | 0.822 |
| 432 congressional districts, 0.3 | 1.21 | **0.32** | not run | 0.727 | 0.697 | not run |
| 432 congressional districts, 1 | 2.24 | **0.58** | not run | 0.790 | 0.772 | not run |
| Norway, 0.3 | 7.14 | **0.36** | 1.54 | 0.562 | 0.256 | 0.300 |
| Canada, 0.3 | 0.82 | **0.48** | 0.73 | 0.815 | 0.742 | 0.617 |

On every map where both were run, "lost land only" loses less land than `coast_weight` 100, and on all of those except Norway it is also rounder.

The low roundness on Norway is expected: main removes the northern part of the country and turns the rest into a rounder body. The input itself has a roundness of 0.01.

Coast distance also improves (US states 0.37 to 0.24, South America 0.48 to 0.38, Norway 0.70 to 0.35). "Both directions" loses about as little land as "lost land only", but rounds less (US states 0.688 against 0.709).

![Norway](norway.png)

![US states, default strength](us-s03.png)

![US states, default strength, zooms](us-s03-zoom.png)

![US states, strength 1](us-s1.png)

![US states, strength 1, zooms](us-s1-zoom.png)

![South America, default strength](sa-s03.png)

![South America, strength 1](sa-s1.png)

![South America on the sphere](sphere.png)

## How much the results change

"Lost land only" compared with main:

| map, strength | area that differs, median region | neighbor pairs changed |
|---|---|---|
| US states, 0.3 and 1 | 5 % and 9 % | 0 of 107 |
| South America, 0.3 and 1 | 3 % and 7 % | 0 |
| 432 districts, 0.3 and 1 | 7 % and 14 % | 2 and 15 of about 1,130 |

All results in the tables are valid, with no overlaps and no empty regions.

## Weight of the second term, and coast_weight

US states. The last row lowers `coast_weight` and the second term together.

| setting | lost land, strength 0.3 | roundness | lost land, strength 1 | roundness |
|---|---|---|---|---|
| main | 0.75 | 0.738 | 1.47 | 0.794 |
| extra weight 0.3x | 0.37 | 0.717 | 0.88 | 0.785 |
| extra weight 1x | 0.25 | 0.709 | 0.51 | 0.778 |
| extra weight 3x | 0.15 | 0.669 | 0.34 | 0.765 |
| `coast_weight` 300, no second term | 0.18 | 0.629 | 0.52 | 0.741 |
| `coast_weight` 10, extra weight 1x | 0.45 | 0.740 | 0.95 | 0.792 |

![Weights at strength 1](weights.png)

The last row matches the roundness of main and still loses about 40 % less land. Arms are kept less well there: 23 % of the width-20 arm is lost (12 % at `coast_weight` 30).

## Run time and memory

One run each, two threads. The second term is compiled in the prototype, but not optimized.

| map, strength | time, main | time, lost land only | peak memory, main to lost land only |
|---|---|---|---|
| US states, 0.3 | 5.4 s | 5.5 s | 400 to 432 MB |
| US states, 1 | 6.7 s | 7.3 s | 402 to 422 MB |
| South America, 1 | 2.8 s | 3.6 s | 355 to 380 MB |
| Norway, 0.3 | 2.6 s | 1.8 s | 391 to 413 MB |
| 432 districts, 0.3 | 60 s | 51 s | 527 to 694 MB |
| 432 districts, 1 | 80 s | 73 s | 620 to 594 MB |

The extra search costs little, because only the points outside the land need a nearest-coast search and arms no longer have to be pulled in. The memory difference on the districts at 0.3 was not examined.

Longer runs (tighter stop tests) do not undo the gain: lost land stays the same on US states at strength 1 (0.51), South America (0.37, 0.69) and Norway (0.36). The input points are fixed, so the descent cannot slide them out of the way.

## A weight that depends on local land width

This is not a simpler way to the same result. It works for some arm widths (20) and not for others (10). On the maps it either loses more land than the second term or rounds much less (South America: 0.34 lost, roundness 0.620 against 0.742), and it needs a width setting and a measurement of the width. It was also 2 to 3 times slower in this unoptimized form.

## Sphere

Each landmass is projected and run by the same engine, so the term applies unchanged. The gain on South America is larger than in the flat projection. Only South America was run; a world map with obstacles between several landmasses was not.

## Later work

- **Merging parts of one region** (issue [539](https://github.com/bright-fakl/carto-flow/issues/539)): the old coasts along a strait end up inside land after a merge and cost nothing. "Lost land only" should not resist merging, while "both directions" would pull the strait open. Not tested.
- **Following vertices** (issue [540](https://github.com/bright-fakl/carto-flow/issues/540)): the term does not pair input and result vertices, so it does not interfere. Arms that are kept should be easier to follow than arms that are gone.

## Recommendation

1. Add the **lost land** term to the coast pull, with the same weight as `coast_weight`, and no new parameter. It belongs to `coast_weight`: with 0 both terms are off.
2. Keep the default `coast_weight` of 30. If the small loss of roundness is not wanted, 10 is the alternative, at the price of the last table's last row.
3. Do not add "both directions", inlet filling or a width-dependent weight.

Before merging, judge the figures: every map with a coast changes.

One choice is a matter of taste, not of measurement: whether large bays such as Hudson Bay should stay open. "Lost land only" leaves that as it is today. Keeping them open needs "both directions" or a separate setting.

## Limits of this study

- The pull goes to the nearest result coast, which can belong to another part or landmass.
- Land covered by a different region counts as covered. The term keeps land in place, not each region in place.
- Not tested: `adhesion`, `release`, `coast_floor`, `allow_split`, `target_areas`, counties, Europe, thousands of regions.
- Very small islands are moved as rigid shapes and are not part of either coast term.
- Run times are single runs and can be off by about 20 %.

## Prototype

[proto.py](proto.py) holds all variants. It patches the library in the running process: `proto.install(mode="cover", back=1.0)` gives "lost land only", `mode="both"` both directions, `closing=1` the filled inlets and `width=8` the width weight. In the library this would be one compiled function next to `coast_energy` and a list of input coast points stored with the outline.

## Pulling only toward a landmass's own coast

With the pull going to the nearest result coast of any landmass, a neighbor can take over lost land: it bulges toward the lost points and the arm recovers less. Pulling each input coast point only toward the coast of the landmass it came from, and counting it as covered only by that landmass, removes this. An implementation needs this rule.

| test shape (arm 20 wide), default settings | main | any coast | own coast |
|---|---|---|---|
| arm alone | 52% | 5% | 5% |
| separate land beside the arm | 45% | 26% | 5% |
| separate land beyond the tip | 45% | 13% | 4% |

Values are the share of the arm length lost. Tested on these shapes only, not on real maps.

![Pull toward any coast against own coast only](own-coast.png)
