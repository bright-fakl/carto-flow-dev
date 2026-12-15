---
title: Documentation of the scaling of separate landmasses
description: Explanation page, how-to, gallery example and performance sections for component_scaling="flow".
kind: pr
pr: 300
url: https://github.com/bright-fakl/carto-flow/pull/300
topic: flow
project: carto-flow
branch: docs/component-scaling
base: main
date: 2026-12-15 12:00
before: main @ 7d1b6f7
after: docs/component-scaling @ d169ec8
inputs: world countries and US states, population
---

## Change

Documentation only. New explanation page, how-to and gallery example; new sections on the performance page.

## How-to figures

![US with Alaska and Hawaii](us.png)

![Alaska enlarged](alaska.png)

![world](world.png)

![overlap of landmasses](overlap.png)

![grid carried as landmarks](landmarks.png)

## Benchmark, local run with one thread

![runtime](runtime.png)

| map | grid | component_scaling | time | status | largest error |
|---|---|---|---|---|---|
| world-sphere | 256 | none | 1.7 s | completed | 162 % |
| world-sphere | 512 | none | 2.2 s | completed | 14 % |
| world-sphere | 256 | prescale | 0.7 s | converged | 10 % |
| world-sphere | 512 | prescale | 0.8 s | converged | 8 % |
| world-sphere | 256 | flow | 5.1 s | converged | 10 % |
| world-sphere | 512 | flow | 7.8 s | converged | 10 % |
| world-plane | 256 | none | 0.5 s | stalled | 6463 % |
| world-plane | 512 | none | 1.0 s | completed | 2525 % |
| world-plane | 256 | prescale | 0.3 s | stalled | 4154 % |
| world-plane | 512 | prescale | 0.5 s | stalled | 3626 % |
| world-plane | 256 | flow | 3.5 s | converged | 10 % |
| world-plane | 512 | flow | 4.1 s | converged | 7 % |
| us-plane | 256 | none | 0.5 s | converged | 10 % |
| us-plane | 512 | none | 0.6 s | converged | 9 % |
| us-plane | 256 | prescale | 0.7 s | converged | 8 % |
| us-plane | 512 | prescale | 0.8 s | converged | 6 % |
| us-plane | 256 | flow | 1.8 s | converged | 5 % |
| us-plane | 512 | flow | 3.0 s | converged | 4 % |
