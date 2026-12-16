---
title: "Voronoi on the sphere: option for the stall rule"
description: SphereBackend(stall_iterations=...) sets when a solve that stopped improving gives up.
kind: pr
pr: 309
url: https://github.com/bright-fakl/carto-flow/pull/309
topic: voronoi
project: carto-flow
branch: feat/voronoi-sphere-stall-option
base: main
date: 2026-12-15 23:58
before: main
after: feat/voronoi-sphere-stall-option
inputs: none
---

## Changes

| value | behavior |
|---|---|
| `SphereBackend()` or `stall_iterations=20` | the area solve stops when its error has not fallen by 1 % in 20 iterations, as before |
| `stall_iterations=100` | a slowly converging solve gets more time |
| `stall_iterations=None` | the solve runs until no step reduces the error or its 200 iterations are used |

The 1 % threshold is not an option. The default results do not change, so there is no figure.
