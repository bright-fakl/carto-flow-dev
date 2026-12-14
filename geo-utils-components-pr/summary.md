---
title: "Refactor: component detection in geo_utils.components"
description: Component detection moves into its own module; no result changes.
kind: pr
pr: 277
url: https://github.com/bright-fakl/carto-flow/pull/277
topic: flow
project: carto-flow
branch: refactor/geo-utils-components
base: main
date: 2026-12-13 19:50
related: flow-combined-prescale-study
after: refactor/geo-utils-components @ d5a182a
---

The first step of component scaling in the flow cartogram. The functions that find connected components move out of the
pre-scaling modules, including the detection used on the sphere, which also finds borders across the antimeridian. Imports
work as before.

No figures: no result changes. With `prescale_components` on, the US and world maps (plane and sphere, with landmarks and
displacement coordinates), the direct pre-scaling functions and the Voronoi pre-scaling match `main` exactly.
