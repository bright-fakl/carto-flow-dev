---
title: Default grid of the flow cartogram: 256 or "auto"
description: Recommendation: keep 256. "auto" is more accurate on hard inputs (districts by minority population, counties, world), but as a default it raises on the sphere and in morph_geometries, changes results that already converge, and costs up to 17 times the run time and 400 MB more memory. Raising n_iter does nothing on 256.
kind: exploration
topic: flow
status: led-to
date: 2026-12-27 12:30
before: main @ 9b2f174 (MorphOptions default grid=256, n_iter=500)
after: not a change; grid="auto" passed as an option
inputs: US states (49), congressional districts (432), counties (3,108, EPSG:5070), Texas and Northeast counties, world without Antarctica (EPSG:8857), world on the sphere, squares of 1, 2 and 9 regions; NUMBA_NUM_THREADS=2 on a shared machine
closed: 2027-01-02 02:20
---

## Recommendation

Keep `grid=256` and `n_iter=500`. Point users to `grid="auto"` for runs that stall (the stall warning says "a finer grid=" and could name it, for flat maps).

The accuracy argument favors `"auto"`: in no tested flat case does it leave more regions off by more than 10 % than 256 does. Against changing the default:

- **It raises where 256 works.** The sphere does not support a ladder: `projection="sphere"`, and `projection="auto"` on the world dataset, raise with default options. So do `morph_geometries` and `MorphOptions().get_grid()`.
- **Silent option loss.** The deprecated `grid_margin` and `grid_square` are ignored with `"auto"`.
- **Results change where nothing was wrong** (table below).
- **Cost** on some inputs: districts by Hispanic population 1.2 s to 20 s, and about 400 MB more memory when the ladder reaches 2048.

If the default should change anyway, 3.0.0 is the release for it. It needs: 256 on the sphere and in the low-level functions (or a ladder there), handling of `grid_margin`/`grid_square`, new text for `preset_balanced` ("the same values as `MorphOptions()`"), and about 26 tests reviewed.

## What changing would cost in results

Area difference between the 256 and `"auto"` outputs, for cases where both converge:

| case | symmetric difference / area, total | median centroid shift (region widths) |
|---|---|---|
| nine squares | 5 % | 0.01 |
| states, population | 8 % | 0.02 |
| Northeast counties | 22 % | 0.07 |
| world, population (neither converges) | 43 % | 0.29 |
| districts, population | 83 % | 0.22 |

`"auto"` starts at the coarsest grid that resolves the smallest target, which can be 64 or 128. It stops as soon as the tolerances are met, so easy inputs can end less accurate: states by population mean error 0.2 % to 1.2 % (max 0.8 % to 5.7 %), states by poverty 0 to 6 regions off by more than 5 %.

## Results

figure: maps.png — Input outlines, then 256, "auto" with 500 and with 1500 iterations. Color is the area error.
figure: summary.png — Share of regions off by more than 10 %, run time and added peak memory per case.

Regions off by more than 20 % / invalid polygons / seconds. n is the iteration limit.

| case | 256, n=500 | auto, n=500 | auto, n=1500 |
|---|---|---|---|
| states, 4 variables | 0 / 0 / 0.2-0.5 | 0 / 0-1 / 0.2-1.1 | same |
| districts, population | 0 / 12 / 0.9 | 0 / 15 / 0.8 | same |
| districts, Black | 13 / 147 / 1.6 (stalled) | 0 / 70 / 2.9 | same |
| districts, Asian | 3 / 134 / 2.0 (stalled) | 0 / 66 / 5.6 | 0 / 66 / 15 |
| districts, Hispanic | 7 / 80 / 1.2 (stalled) | 0 / 47 / 20 | same |
| counties, population | 1718 / 70 / 2.5 (stalled) | 535 / 176 / 5.0 | 98 / 292 / 20 |
| counties, Black | 2110 / 544 / 2.8 | 1701 / 778 / 6.6 | 1078 / 1396 / 25 |
| counties, Asian | 2309 / 732 / 2.6 | 1994 / 825 / 3.8 | 1153 / 1797 / 21 |
| Texas counties | 28 / 15 / 0.4 | 6 / 16 / 2.6 | 6 / 18 / 8.3 |
| Northeast counties | 0 / 2 / 0.4 | 0 / 4 / 1.3 | same |
| world, population | 10 / 2 / 0.3 | 6 / 2 / 0.7 | 3 / 5 / 5.1 |
| world, GDP | 51 / 7 / 0.3 | 22 / 8 / 0.7 | 5 / 33 / 2.1 |
| world on the sphere | runs (max_iter) | raises | raises |

Tiny inputs (1, 2 and 9 squares, one with a 1000:1 ratio, one with a zero value): all converge with both. `"auto"` uses 64 or 128, runs faster, and leaves 4 and 1 invalid polygons on the skewed and zero-value squares, where 256 leaves none.

Memory added by a run: 6-50 MB at 256; 110-130 MB when `"auto"` reaches about 1000; 390-550 MB at about 2000 (process peak about 0.8 GB).

Vertices: the morph adds none. With counties densified to 1 km, invalid polygons fall to 1 (256), 17 (auto, 500) and 115 (auto, 1500), and run times rise to 10, 21 and 54 s. Accuracy with 1500 iterations improves to 40 regions off by more than 20 %.

## n_iter

- On 256, `n_iter=1500` changes nothing on the tested stalled cases: the stall rule ends the run first.
- With `"auto"`, `n_iter` is the total over all levels. A run that converges or stalls before 500 is unaffected.
- A coarse level that keeps improving slowly can use the whole budget, so the ladder never refines. Counties by population: in EPSG:5070 the 512 level takes all 500 iterations (535 off by more than 20 %); in the bundled ESRI:102008 it stalls at 380 and 1024 takes the rest (112 off). The result depends strongly on this.
- A higher limit is not uniformly better: counties by Black and Asian population get about twice the invalid polygons at 1500, Asian with a higher mean error (351 % to 429 %) and 6 % overlap.

So a change of the grid default does not need a change of `n_iter`. Raising it is a separate question, and it matters only with a ladder.

## Other users of the default

| user | grid today | effect of a new default |
|---|---|---|
| `preset_fast`, `preset_balanced`, `preset_high_quality` | 128, 256, 512 (explicit) | none |
| Voronoi `premorph=True` | `preset_balanced` with `n_iter=400` | none |
| Voronoi `premorph=MorphOptions(...)` without `grid` | default | changes |
| tile pre-morph | `MorphOptions(n_iter=100)` | changes |
| grouped cartogram, method "flow" | the caller's options, else default | changes |
| component scaling (`"prescale"`, `"flow"`) | part of the morph, same grid | changes |
| `workflow.results` | one entry per pass | one per ladder level |

- Tile pre-morph, states sized by House seats: 256 ends at the 100-iteration limit with mean error 14 % (max 162 %); `"auto"` converges with 1.5 % (max 6 %). Worth a separate look, whatever the default is.
- Voronoi premorph on counties by population (`n_iter=400`): 1591 regions off by more than 20 % at 256, 215 with `"auto"`.
- Component scaling: `"auto"` is as good or better on population (states, districts, world); world by GDP with `"prescale"` improves from 30 to 3 regions off by more than 20 %, at 12 s against 0.4 s.

## Tests with the default patched

On a scratch copy with the default set to `"auto"`, the flow, Voronoi and grouped tests gave 926 passed, 23 failed, 3 errors. The 26 pass without the patch. Most are sphere cases that raise; the others assert the current default, iteration counts or warnings.

## Scripts

`run.py CASE CONFIG` runs one case (`data/results.jsonl`, `data/extra.jsonl`), `premorph.py` the Voronoi and tile pre-morph comparison (`data/premorph.txt`), `make_figures.py` the figures. Times are single runs.
