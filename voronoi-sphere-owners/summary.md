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
after: perf/voronoi-sphere-owners @ d74fac4
inputs: Natural Earth countries with a population (177) with and without premorph, 100 and 50 random countries, Europe, Africa, the 12 largest, continents
---

Issue 385, PR 3 (decision D-3 of the voronoi-sphere thread). Study: `sphere-area-kernel-study`; PR 2: `voronoi-sphere-kernel`. The results are identical, so there is no before/after figure.

## What changed

- `_sphere_kernels.py`: `sample_blocks` groups the samples once per run by 6 degree cells of longitude and latitude and returns, per group, its middle and an angle around it that holds it. `owners` takes these groups: per group it keeps only the generators that can own a sample there, then finds the owner of each sample among them as before (first of equal values).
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

Same machine, each side in its own process, the two sides running at the same time with 2 threads each; minimum of 3 runs. `areas` is the number of calls of `_Land.areas` (full and single-cell evaluations), `owners` the number of owner searches.

| input | n | run before | run after | `_owners` before | `_owners` after | areas before / after | owners before / after | max / mean error (both) |
|---|---|---|---|---|---|---|---|---|
| 177, no premorph | 177 | 9.55 s | 5.50 s | 4.70 s | 0.64 s | 20 585 / 20 585 | 630 / 630 | 0.217 / 0.0232 |
| 177, premorph | 177 | 11.47 s | 7.07 s | 4.99 s | 0.51 s | 9 623 / 9 623 | 630 / 630 | 0.130 / 0.0033 |
| 100 random | 100 | 6.05 s | 4.79 s | 1.51 s | 0.26 s | 30 802 / 30 802 | 630 / 630 | 0.069 / 0.0055 |
| 50 random | 50 | 3.05 s | 2.66 s | 0.44 s | 0.11 s | 15 979 / 15 979 | 630 / 630 | 0.248 / 0.0440 |
| Europe | 39 | 0.77 s | 0.68 s | 0.28 s | 0.11 s | 57 / 57 | 630 / 630 | 0.235 / 0.0397 |
| Africa | 51 | 2.25 s | 1.42 s | 1.14 s | 0.31 s | 5 / 5 | 630 / 630 | 0.163 / 0.0142 |
| 12 largest | 12 | 0.99 s | 1.09 s | 0.16 s | 0.10 s | 1 091 / 1 091 | 630 / 630 | 0.083 / 0.0212 |
| continents | 6 | 1.21 s | 1.39 s | 0.15 s | 0.23 s | 14 / 14 | 630 / 630 | 666 / 117.9 (infeasible weights, same before) |

The owner search is 7 to 10 times faster on the 177 countries, 2 to 6 times on 40 to 100 regions. With 12 or fewer regions there is little to prune and the groups cost as much as they save; the differences in the run time of the small inputs (0.1 to 0.2 s either way) are within the run-to-run noise of this machine.

### Identical results

Area errors per region, positions of the generators and the convergence history, before against after, for all eight inputs: maximum difference 0.0 (bit-identical). Evaluation counts identical (table).

### Tests

- `tests/test_voronoi_sphere.py`: the pruned search equals the brute-force argmax (`array_equal`) for 3 sample sets (random, the seam at longitude 180 with both poles, one pole) times 8 generator sets (random weights, weights at plus and minus 12 (cells near the limit of empty), equal weights, duplicate generators (exact ties), poles and the seam, a single generator, two generators, a generator that owns nothing) with group sizes of 6 degrees, 0.5 degrees and the whole sphere; a dense cover of the earth. With the bound loosened by 5 % of the generator size, 20 of these 25 tests fail.
- All voronoi tests: 220 passed; mypy and pre-commit clean.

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
- A group is a 6 degree cell; a polar group is a thin slice of the cap. Any group size gives the same owners; the size only sets the speed. One owner search of the 177-country samples with random generators and weights takes 3.7, 1.9, 0.7 and 0.4 ms with cells of 2, 3, 6 and 12 degrees (bound step against samples tested); 6 degrees was chosen without trying other sizes in full runs.
- Not verified: CI beyond the local run; the 3 to 10 times of the study estimate holds for the owner search (7 to 10 times at 177), not for the run (1.5 to 1.7 times at 177).
