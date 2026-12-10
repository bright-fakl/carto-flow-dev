---
title: "Tilegram format 1.0 after review"
description: The format, reading and documentation changes of the tilegram decisions, stacked on from_tilegram; one set of validity rules, GeoJSON rings, no layout or drawing fields, and a format specification page.
kind: pr
pr: 259
url: https://github.com/bright-fakl/carto-flow/pull/259
topic: symbol
project: carto-flow
branch: feat/tilegram-format
base: feat/from-tilegram
date: 2026-12-10 23:30
before: feat/from-tilegram
after: feat/tilegram-format
related: tilegram-format-1-0-decisions, from-tilegram-pr, save-values-pr
inputs: US states without AK and HI on a hexagon lattice; test grids and hand-written documents.
---

## Change

All items of [tilegram-format-1-0-decisions](../tilegram-format-1-0-decisions/) under format changes, carto-flow changes and documentation. No public API is added beyond what that page lists.

## Before

![before](fig_before.png)

## After

![after](fig_after.png)

`from_tilegram` draws full tiles, so its symbols are 10 % larger in area than the computed ones, which keep the 5 % spacing. `apply_tilegram` keeps the symbols of the cartogram. The document loses `constraints`, `window` and `scale` (32 to 28 kB).

## Interpretations to check

The decisions page does not settle these; each was chosen as follows.

1. **Both checks count in the metrics.** `n_split_groups` counts split regions plus split contiguous groups of two or more regions; `n_stray_tiles` counts each stray tile once.
2. **Outlines with many parts.** A region may be in as many pieces as its outline has parts, as the page says. carto-flow writes outlines with all islands, so `from_tilegram` allows more pieces than the layout does: the layout counts only parts large enough for a tile. A state with many islands and several tiles can be split without being reported.
3. **Group outlines** that are closer than 5 % of a tile width count as one part, because outlines are simplified one by one.
4. **Sizing column** is `size`, else `tile_count`.
5. **A document without any assigned tile** loads, since a region with no tiles is valid.
6. **`title`** is not kept by `from_tilegram`: carto-flow does not use it.
7. **Computed `apply_tilegram`** still counts pieces by the layout's rule; the `contiguous` flag of the document does not change the cartogram.
8. A prototile index that does not exist, dependent basis vectors and a polygon without area are rejected as values of the wrong type. A shape naming an unknown *group* is accepted: the validity table names regions only.

## Checks

- Full test suite: 2363 passed, 2 skipped, 4 xfailed.
- pre-commit, mypy and deptry pass.
- `mkdocs build -s` passes with notebook execution switched off. With execution, `compact-regions.ipynb` fails in this environment; this PR does not touch it.
- The example of the format page is loaded by a test.

## Not done

- The test of the specification by a fresh agent.
- Nothing is merged. The stack does not contain the newest `main` (#240).
