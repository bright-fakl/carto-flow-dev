---
pr: 16
title: "isotile: bounded temporary memory in cover and fill_region"
description: fill_region for about 122,000 tiles used 0.5 to 1.1 GB of temporary memory for a 9 MB result, because the straight-outline branch of cover clipped all candidate tiles at once and the clipping multiplied the point count per tile by 16. The tiles are now tested in chunks, only tiles on the region boundary are clipped, and the point arrays stay compact; the RSS growth is 17 to 50 MiB, the calls are 1.2 to 11 times faster, and the returned tiles are bit-identical.
kind: pr
topic: symbol
project: isotile
url: https://github.com/bright-fakl/isotile/pull/16
branch: fix/cover-memory
base: main
date: 2026-12-26 01:00
before: bright-fakl/isotile main at ecd430f
after: fix/cover-memory @ d549a38 (5,101 passed, 206 skipped locally)
inputs: fill_region on a 1000 x 500 rectangle (hexagon, hexagon rotated by 37 degrees, square, IH7, puzzle_piece), peak RSS growth and time of single runs; old and new code compared on all 81 types
---

`fill_region` for about 122,000 square or IH7 tiles used 0.7 to 1.1 GB of temporary memory for a 9 MB result.

## Cause

- With straight outlines, `cover` passed all candidate tiles to `_overlap_area` at once, including the tiles inside the rectangle (only the curved branch skipped those).
- `_overlap_area` kept a rectangular array by writing two points per edge at each of the four sides, so the point count per tile grew 16 times (6 to 96 for a hexagon), mostly repeats.
- All tiles of the cell range that bounds the rectangle were built, with their vertices, before any was selected.

## Fix

- The tiles of the cell range are built and tested in chunks of at most 200,000 outline points; only the selected ones are kept.
- One code path for straight and curved outlines: tiles inside the rectangle are kept, tiles whose bounding box misses it are dropped, the rest are clipped.
- Clipping skips zero-length edges and packs the points to the width of the longest polygon after each side.

The returned tiles (cells, aspects, transforms, order) are bit-identical to before in 7,992 comparisons of old and new code (1.13 million tiles): all 81 types, random parameters and edge curves, rotations, both outline options, thin regions, origins up to 1e10, several chunk sizes, and rectangles whose sides lie on tile borders.

## Memory and time

`fill_region` on a 1000 x 500 rectangle; growth of the process peak RSS during the call, single runs on one machine:

| Case | Tiles | RSS growth before | after | Time before | after |
|---|---|---|---|---|---|
| hexagon | 84,091 | 831 MiB | 17 MiB | 1.32 s | 0.29 s |
| hexagon, rotated | 84,021 | 818 MiB | 17 MiB | 1.63 s | 0.19 s |
| square | 122,512 | 723 MiB | 21 MiB | 1.09 s | 0.10 s |
| IH7 | 122,227 | 1063 MiB | 21 MiB | 1.97 s | 0.25 s |
| puzzle_piece (curved) | 122,512 | 539 MiB | 50 MiB | 2.67 s | 2.19 s |
| hexagon, larger tiles | 10,203 | 104 MiB | 10 MiB | 0.15 s | 0.03 s |

Small calls are not slower (20 to 500 tiles: 0.9 to 7 ms before and 0.9 to 2 ms after for hexagons, 19 to 78 ms before and 6 to 30 ms after for `puzzle_piece`).

The memory beyond the chunk size is that of the result, which is held twice while the chunks are joined.

