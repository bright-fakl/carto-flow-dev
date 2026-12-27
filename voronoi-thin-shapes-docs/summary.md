---
title: "Document that Voronoi cells do not follow thin shapes"
date: 2026-12-27
kind: pr
project: carto-flow
pr: 522
url: https://github.com/bright-fakl/carto-flow/pull/522
related: voronoi-thin-shapes
---

**Cause.** A Voronoi cell is built from one generator and is convex before clipping. With premorph it takes the region's new area and position, not its outline, and thin shapes are not followed.

**Fix.** No code change. The algorithm page and the `premorph` docstring now say so, and point to the flow cartogram where outlines matter. The measurements and the options considered are in the [study](../voronoi-thin-shapes/index.html).
