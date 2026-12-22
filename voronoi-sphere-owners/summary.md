---
title: Voronoi on the sphere - pruned owner search
description: The owner search of the relaxation tests only the generators that can reach a group of nearby samples; the bound is exact, so the owners and the results are identical. Profile before, run time and evaluation counts before and after.
kind: pr
pr: 388
url: https://github.com/bright-fakl/carto-flow/pull/388
topic: voronoi
project: carto-flow
branch: perf/voronoi-sphere-owners
base: main
date: 2026-12-22
before: origin/main @ cc6a268
after: perf/voronoi-sphere-owners @ 8ba3631
inputs: Natural Earth countries with a population (177) with and without premorph, 100 and 50 random countries, Europe, Africa, the 12 largest, continents
---

Issue 385, PR 3 (decision D-3 of the voronoi-sphere thread). Study: `sphere-area-kernel-study`; PR 2: `voronoi-sphere-kernel`. The results are identical, so there is no before/after figure.

## What changed

- `_sphere_kernels.py`: `sample_blocks` groups the samples once per run by 8 degree cells of longitude and latitude and returns, per group, its middle and an angle around it that holds it. `owners` takes these groups: per group it keeps only the generators that can own a sample there, then finds the owner of each sample among them as before (first of equal values).
- `sphere.py`: `_owners` takes the groups; the relaxation computes them once.
- The bound: with `c` a scaled generator (`|c| = exp(offset / 2)`), `u` the middle and `r` the angle of a group, every sample `s` of the group has `s.c` between `|c| cos(angle(u, c) + r)` and `|c| cos(max(angle(u, c) - r, 0))`. A generator whose upper value is below the largest lower value of any generator cannot own a sample of the group. The bound is exact; `r` carries 1e-9 rad for rounding. There is no tolerance in the result and no special case (poles, longitude 180, a single generator and zero-size groups follow from the formulas).
- Planar code is unchanged: a hash of the cells of two flat runs (South America in EPSG:3857, default and `premorph=False`) is identical before and after.

## Evidence

### Profile before (origin/main, 2 threads)

`_owners` is 630 calls, 92 697 samples for the 177 countries. Times are the minimum of 3 runs in one process; the total includes the flow morph for `premorph`.

| input | run | `_owners` | share of the run |
|---|---|---|---|
| 177, no premorph | 9.55 s | 4.70 s | 49 % |
| 177, premorph | 11.47 s | 4.99 s | 44 % |
| 100 random | 6.05 s | 1.51 s | 25 % |
| 50 random | 3.05 s | 0.44 s | 14 % |
| Africa | 2.25 s | 1.14 s | 51 % |
| Europe | 0.77 s | 0.28 s | 36 % |
| 12 largest | 0.99 s | 0.16 s | 16 % |
| continents | 1.21 s | 0.15 s | 12 % |

Under cProfile the 177 run without premorph spends 4.25 of 9.9 s in `_owners` (43 %); with premorph 4.7 of 16.7 s (28 %, the profile slows the morph). The rest is the exact solve (`areas`, 3 to 4 s).

### Time and evaluations, before and after

Same machine, each side in its own process, the two sides running at the same time with 2 threads each; minimum of 3 runs. `areas` is the number of calls of `_Land.areas` (full and single-cell evaluations), `owners` the number of owner searches. These run times come from a later run than the profile above.

| input | n | run before | run after | `_owners` before | `_owners` after | areas before / after | owners before / after | max / mean error (both) |
|---|---|---|---|---|---|---|---|---|
| 177, no premorph | 177 | 8.23 s | 4.98 s | 4.05 s | 0.42 s | 20 585 / 20 585 | 630 / 630 | 0.217 / 0.0232 |
| 177, premorph | 177 | 9.95 s | 6.58 s | 4.17 s | 0.46 s | 9 623 / 9 623 | 630 / 630 | 0.130 / 0.0033 |
| 100 random | 100 | 5.09 s | 4.20 s | 1.29 s | 0.20 s | 30 802 / 30 802 | 630 / 630 | 0.069 / 0.0055 |
| 50 random | 50 | 2.52 s | 2.40 s | 0.45 s | 0.10 s | 15 979 / 15 979 | 630 / 630 | 0.248 / 0.0440 |
| Europe | 39 | 0.96 s | 0.78 s | 0.35 s | 0.13 s | 57 / 57 | 630 / 630 | 0.235 / 0.0397 |
| Africa | 51 | 1.98 s | 1.43 s | 1.09 s | 0.31 s | 5 / 5 | 630 / 630 | 0.163 / 0.0142 |
| 12 largest | 12 | 0.96 s | 0.97 s | 0.15 s | 0.11 s | 1 091 / 1 091 | 630 / 630 | 0.083 / 0.0212 |
| continents | 6 | 1.59 s | 1.62 s | 0.20 s | 0.21 s | 14 / 14 | 630 / 630 | 666 / 117.9 (infeasible weights, same before) |

The owner search is about 9 to 10 times faster on the 177 countries and 3 to 7 times on 39 to 100 regions. With 12 or fewer regions there is little to prune, and the run time does not change beyond noise.

### Identical results

Area errors per region, positions of the generators and the convergence history, before against after, for all eight inputs: maximum difference 0.0 (bit-identical). Evaluation counts identical (table).

### Tests

- `tests/test_voronoi_sphere.py`: the pruned search equals the brute-force argmax (`array_equal`) for 3 sample sets (random, the seam at longitude 180 with both poles, one pole) times 8 generator sets (random weights, weights at plus and minus 12 (cells near the limit of empty), equal weights, duplicate generators (exact ties), poles and the seam, a single generator, two generators, a generator that owns nothing) with group sizes of 8 degrees, 0.5 degrees and the whole sphere; a dense cover of the earth. With the bound loosened by 5 % of the generator size, 20 of these 25 tests fail.
- All voronoi tests: 220 passed; mypy and pre-commit clean.

### Cell size

The size of the cells sets only the speed: the owners are the same at any size. The 630 owner searches of real runs were replayed at each size (2 threads, best of 4, grouping included). Time relative to the best size of each input:

| input | 4° | 6° | 8° | 10° | 12° | 15° |
|---|---|---|---|---|---|---|
| world, 177 | 2.01 | 1.28 | 1.04 | 1.00 | 1.03 | 1.12 |
| world, 177 premorph | 1.68 | 1.12 | 1.00 | 1.08 | 1.14 | 1.34 |
| world, 100 | 1.89 | 1.29 | 1.05 | 1.00 | 1.07 | 1.06 |
| world, 50 | 1.65 | 1.21 | 1.05 | 1.02 | 1.00 | 1.04 |
| Africa, 51 | 1.00 | 1.27 | 1.51 | 1.92 | 2.55 | 2.91 |
| Europe, 39 | 1.11 | 1.00 | 1.17 | 1.26 | 1.44 | 1.75 |
| 12 largest | 1.26 | 1.07 | 1.02 | 1.00 | 1.02 | 1.03 |
| continents, 6 | 1.40 | 1.17 | 1.13 | 1.10 | 1.04 | 1.02 |
| 177, resolution 200 | 3.94 | 2.22 | 1.50 | 1.20 | 1.08 | 1.00 |
| 177, resolution 800 | 1.24 | 1.00 | 1.07 | 1.11 | 1.24 | 1.49 |
| average | 1.72 | 1.26 | 1.15 | 1.17 | 1.26 | 1.38 |
| worst | 3.94 | 2.22 | 1.51 | 1.92 | 2.55 | 2.91 |

8 degrees has the lowest average and the lowest worst case. The best size depends on the input, from 4 degrees (Africa, dense samples on a compact area) to 15 degrees (resolution 200) and beyond (continents). The size is not adapted to the input: after the pruning the owner search is about a tenth of the run.

## Representative code

```python
for j in range(len(scaled)):
    c = centers[g] . scaled[j] / size[j]            # cosine of the angle to the middle of the group
    s = math.sqrt(1.0 - c * c)
    upper[j] = size[j] * (c * cos_r + s * sin_r if c <= cos_r else 1.0)
    floor = max(floor, size[j] * (c * cos_r - s * sin_r if c >= -cos_r else -1.0))
near = np.flatnonzero(upper >= floor)               # the generators that can own a sample of the group
```

## As built

- About 45 lines in `_sphere_kernels.py` (compiled, parallel over the groups) and 3 in `sphere.py`; the numpy grouping runs once per solve (about 0.01 s for 92 697 samples).
- A group is an 8 degree cell; a polar group is a thin slice of the cap.
- The 3 to 10 times of the study estimate holds for the owner search (9 to 10 times at 177), not for the run (1.5 to 1.7 times at 177).
