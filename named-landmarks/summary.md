---
title: "Landmarks as a dict of named GeoDataFrames"
description: The cartogram functions and compaction take landmarks by name and return them under the same names.
kind: pr
pr: 334
url: https://github.com/bright-fakl/carto-flow/pull/334
topic: landmarks
project: carto-flow
branch: feat/named-landmarks
base: main
date: 2026-12-18
before: "`landmarks` takes one GeoDataFrame; flow returns an array of geometries."
after: "`landmarks` takes a dict of named GeoDataFrames and returns the same."
inputs: US states with one point per state as landmarks.
---

Cartograms do not change, and landmark positions are identical to `main`, so there are no figures.

## Use

```python
result = create_flow_cartogram(states, "Population", landmarks={"cities": cities, "airports": airports})
result.get_landmarks()["cities"]  # GeoDataFrame with the index and columns of `cities`
```

```python
# a set whose name starts with an underscore is not kept in the flow history
result = create_flow_cartogram(states, "Population", landmarks={"cities": cities, "_counties": counties})
result.get_landmarks()["_counties"]     # in the returned state
list(result.get_landmarks(iteration=5))  # ['cities'], with snapshot_every=4
```

```python
symbols = create_symbol_cartogram(states, "Population", landmarks={"cities": cities})
cells = create_voronoi_cartogram(states, weights="Population", landmarks={"cities": cities})
compacted = compact_coverage(states, strength=0.3, landmarks={"cities": cities})
symbols.landmarks["cities"], cells.landmarks["cities"], compacted.landmarks["cities"]
```

## Behavior

| Case | Result |
|---|---|
| one GeoDataFrame or GeoSeries | `TypeError` that shows the dict form |
| no landmarks | `None` |
| set named with a leading underscore | in the input and the returned state; left out of other flow snapshots and of the compaction plot |
| `get_landmarks(uniform=True)` with several sets | each set is corrected by itself |
| `Cartogram.save` and `load` | names, index and columns are kept |
| `morph_geometries` (a list of geometries) | unchanged: a list in, a list out |

Flow landmarks were part of 2.0, so this is a breaking change there; the CHANGELOG and the migration guide give the new form.

## Checks

| Function | Largest difference in position from `main` |
|---|---|
| flow, with `uniform=True` | 0 m |
| Voronoi | 0 m |
| symbol (packing) | 0 m |
| compaction | 0 m |

884 tests in the affected files, mypy and pre-commit pass. The two how-tos and the gallery example that pass landmarks run.

## Not covered

- Landmarks of `explode_geodataframe` and the non-contiguous cartogram exist only in the draft of the grouped cartograms (PR 333). They take the dict form when that branch is rebased on this one.
- The memory saved by underscore sets has not been measured.
