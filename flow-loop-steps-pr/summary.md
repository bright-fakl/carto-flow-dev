---
title: "Refactor: input and velocity steps of the flow morph loop"
description: The two steps of the loop become functions; no result changes.
kind: pr
pr: 281
url: https://github.com/bright-fakl/carto-flow/pull/281
topic: flow
project: carto-flow
branch: refactor/flow-loop-steps
base: main
date: 2026-12-14 04:00
related: flow-combined-prescale-study
after: refactor/flow-loop-steps @ 4a20c87
---

Plan pull request 7 of component scaling. The solver input and the velocity field of `morph_geometries` are computed by
two private functions; component scaling will replace the first and add a field to the second.

No figures: no result changes. 56 runs (US, world, plane and sphere options) are bit-identical to the base with the FFT
plans made with `FFTW_ESTIMATE`. With the default `FFTW_MEASURE`, two runs of the base itself differ on the US with
Alaska by up to 1e-5 m (50 m with `validity="repair-quadtree"`).
