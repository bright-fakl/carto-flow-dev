---
title: A later "flow" run of a workflow uses the landmasses of the input
description: After a run without "flow", the landmasses were detected on the distorted map. They now always come from the input. Little visible change on the maps tried.
kind: pr
pr: 292
url: https://github.com/bright-fakl/carto-flow/pull/292
topic: flow
project: carto-flow
branch: fix/flow-workflow-components
base: main
date: 2026-12-14 19:00
before: main @ 7cbc625
after: fix/flow-workflow-components @ cf6e84c
inputs: US states, world countries; a plain morph followed by "flow"
---

## Change

A workflow that morphed without `"flow"` and then continued with it detected the landmasses on the distorted map. A plain
morph moves parts of one region apart or together, so the landmasses differ: on the US states 1381 polygons fall in
another landmass, on the world 219. They now come from the workflow's input. A single run, and a ladder with `"flow"`
from its first level, are unchanged.

The results of the second run barely change on these maps (world: maximum error 9.98% to 9.59%, invalid polygons 2 to 3).
What a plain run has already distorted, such as Alaska drawn as a thread, stays.

figure: landmasses.png — Input, then the second run before and after the change. Polygons are colored by landmass.
