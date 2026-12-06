---
title: Surface tension for flow cartograms
description: Prototype of a post-pass that makes the regions of a contiguous cartogram more compact while holding their areas, including equal-area maps next to a tile layout.
related: compaction
date: 2026-12-03 16:48
status: led-to
closed: 2026-12-06 00:31
---

# Surface tension for flow cartograms

Prototype, not part of carto-flow. The population-weighted runs and their metrics were produced by a delegated
study (`surface_tension.py`, `run.py`, `extra.py`, `resolution.py`); this summary is written from its report
and was not re-run. The equal-area runs (`equal_area.py`) were added afterwards.

## Question

Can a contiguous flow cartogram make its regions as compact as possible (toward circles) while keeping the
target areas and all neighbor relations, controlled by one strength setting? A web search found shape terms
that preserve the original shape, but no work that rewards compactness.

## Directions

| Direction | Decision |
|---|---|
| Post-pass on the shared-border mesh of a finished cartogram | Prototyped |
| Curvature velocity inside the morph loop | Rejected: breaks the smooth-field guarantee against folds, and the density step undoes the compaction |
| Threshold dynamics, multiphase field or Potts model on a raster | Rejected: small regions need very fine grids, adjacency changes freely, result must be vectorized |
| Capacity-constrained power diagrams | Existing Voronoi cartogram, used as a reference only (default settings, not tuned) |

## Method

- Mesh: snapped coverage; arcs between junctions resampled to sqrt(mean area)/20. Islands without a shared
  border are carried along rigidly.
- Objective: `(1 - s) * anchor + s * mean(P^2 / 4 pi T)`, with one exact area constraint per polygon part.
  Both terms are independent of scale and resolution.
- Solver: projected descent in a smoothing metric with simplified Newton area projection.
- Topology: each vertex moves less than half its clearance per step; arc-length floors keep borders from
  vanishing.
- Outline: fixed, pulled toward the input (with a weight) or free.
- One set of settings for all maps.

## Results: population-weighted

Compactness is `4 pi A / P^2` (1 for a circle, 0.91 for a regular hexagon). Full table in `data/tables.md`.

| Map | Mean compactness, flow / s=1 pull | Minimum, flow / s=1 pull | Largest area error, flow / s=1 pull |
|---|---|---|---|
| US states | 0.31 / 0.72 | 0.05 / 0.26 | 2.3% / 0.3% (island clipping) |
| Europe | 0.43 / 0.80 | 0.05 / 0.20 | 9.0% / 0% |
| Africa | 0.40 / 0.73 | 0.04 / 0.27 | 5.2% / 0% |
| New York districts | 0.31 / 0.65 | 0.09 / 0.19 | 7.4% / 0% |

- All 72 sweep runs and the follow-ups gave valid polygons, no overlaps, and no adjacency lost or gained.
- Run time 15 to 70 s per run (2,300 to 4,000 mesh vertices); the flow cartogram takes 0.1 to 1.4 s.
- Strength acts on a logarithmic scale. US: s = 0.003, 0.01, 0.03, 0.1, 1 gives 0.47, 0.52, 0.57, 0.63, 0.72.
- Outline weight 1 looks almost like a free outline. Weight 30 keeps the outline close (US, s=1: compactness
  0.64). A fixed outline gains least (0.46 to 0.61). In Europe a fixed outline keeps an 8.3% area error,
  because the total area inside a held outline cannot change.
- Spacings of /10, /20 and /40 give compactness within 0.01, but the shapes differ (mean 1 - IoU 0.09 to
  0.15 between /20 and /40): there are many near-equal minima and the 800-iteration cap stops early.
- At s = 0 the pass only corrects areas (largest error below 0.02% on US and similar elsewhere, except where
  a fixed outline prevents it), changing regions by about 2% IoU.

Figures: `<map>_strength_{pull,fixed,free}.png`, `<map>_outline.png`, `<map>_extra.png`.

## Equal-area maps and the tile layout

With every region given the same area, the result is the shape a one-tile-per-region layout has to
approximate. Figures `equal_<map>.png` show the input, the equal-area flow cartogram, three surface tension
settings and a tile layout from the design study.

| Map | Mean compactness: flow / fixed s=0.1 / anchored s=0.1 / pull s=0.5 | Largest area error: flow / anchored |
|---|---|---|
| US states | 0.38 / 0.54 / 0.61 / 0.71 | 7.6% / 0.2% |
| Europe | 0.44 / 0.57 / 0.59 / 0.69 | 7.6% / 0% |
| Africa | 0.43 / 0.59 / 0.61 / 0.72 | 8.4% / 0% |
| South America | 0.44 / 0.57 / 0.60 / 0.69 | 9.2% / 0% |
| Asia | 0.35 / 0.51 / 0.53 / 0.63 | 8.6% / 0% |
| New York districts | 0.30 / 0.44 / 0.47 / 0.61 | 9.6% / 0% |

The flow cartograms report convergence at the default tolerances, which allow these maximum errors.

Observations from the figures:

- US: interior states move toward a honeycomb, close to the tile layout. With the anchored outline, Florida,
  Texas and New England stay recognizable. This is the strongest result.
- South America, Asia, New York: regions that the equal-area morph squeezes into slivers (Brazil, China,
  India, the long upstate New York districts) stay slivers. Surface tension does not widen them.
- Europe and Africa: dense groups and enclaves become circles inside crescent-shaped neighbors (Moldova,
  Lesotho, Burundi).
- Consequence for the tile work: the compacted equal-area map is not yet a usable target for assigning
  tiles. It inherits the distortion of large regions that was the objection to the equal-area reference. It
  would need compaction during the morph, or an explicit minimum width, to change that.

## Defects

- Shared borders shrink to near points, so regions look like a string of beads (Morocco and Algeria, New York
  districts, the Balkans).
- Thin regions stay thin (Chad, Togo, Benin, Norway, Sweden, Nevada): the clearance limit freezes them.
- Small regions barely change under population weights (DC, Delaware, Rhode Island).
- Enclaves become circles inside a ring-shaped neighbor.
- Resampling the mesh smooths coastlines even at s = 0.

## Recommendation

Not ready for carto-flow. Needed first:

1. A strength parameter on a logarithmic scale.
2. A minimum border length relative to the original border.
3. A default outline weight in the tens.
4. A way to widen thin regions, and faster convergence (numba kernels, fewer solves per step).

Possible API: a module `carto_flow.flow_cartogram.compaction` with
`compact_regions(geometries, values, strength, outline="pull")` and `Cartogram.compact()`, outside
`MorphOptions` and off by default. Estimated 900 to 1,200 lines plus tests. No new dependency.

## Outcome (2026-12-06)

The method is `compact_coverage` in carto-flow#213, which closes issue 212.
