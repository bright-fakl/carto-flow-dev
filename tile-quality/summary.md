---
title: "Tiles layout: error rates, run time and the optimizer"
description: Error rates over 49 inputs, and the measurements that led from the integer program to simulated annealing.
kind: exploration
topic: symbol
project: carto-flow
related: tile-single-assignment-pr, tile-grouped
date: 2026-12-05 12:00
inputs: 33 single-tile maps (US states, continents, congressional districts, counties), 8 group_by and 8 tile_count inputs; hexagon lattice.
status: led-to
closed: 2026-12-06 00:31
---
## Error rates

`harness.py` runs a checkout's tiles layout (or mosaic, `LAYOUT=mosaic`) over all inputs; `--summary` totals the JSON files: `base210.json`, `base215.json` (integer program), `anneal.json`, `mosaic.json`, `c1.json` (compactness 1). The totals are in the page of the pull request.

## Optimizer

- `compare_plain.txt`: objective of the integer program against a first annealing prototype (`anneal.py`, `study.py`, `tune.py`; these match the library at commit f8c4d02). Annealing was equal or lower on all but one map, Washington counties (11.4 against 11.0).
- Schedules, restarts and temperatures differed by little; four times more moves brought all maps close to the best known value, so speed per move mattered most.
- A move that pushes a straight row of tiles reduced the spread between runs on large maps.
- At 100,000 moves per region the objective was close to the best found with 200,000; the library takes the best of four runs of 50,000 on threads.

## Outcome (2026-12-06)

The error rates and run times describe the optimizer of carto-flow#215.
