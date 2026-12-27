---
title: "Benchmarks measure peak memory; partial runs keep stored results"
description: Peak memory of every benchmark case next to its run time, and the cause of the failed benchmark workflow run
kind: pr
pr: 503
url: https://github.com/bright-fakl/carto-flow/pull/503
issue: 113
topic: infra
project: carto-flow
branch: feat/benchmark-memory
base: main
date: 2026-12-26
---

figure: flow-memory.png — Flow cartogram, serial: peak memory added by one call against the grid size, on the benchmark runner.

## Why the last workflow run failed

Run 49436958791 (branch `docs/component-scaling`) had 147 cases pass and one fail:
`test_compaction_vertices_runtime[500]` loaded the US states with `simplify=500`, which downloads census data and needs
an API key that the runner does not have. The version of this benchmark on `main` adds vertices to the bundled data
instead, so `main` does not fail there. The failed case also stopped the workflow before it committed anything.

## How memory is measured

- The value is the high-water mark of the resident memory of the process (`VmHWM` in Linux), set back before the call.
  It holds every allocation: Python, numpy, numba and GEOS.
- Every case runs in a new process of its own, in a pass apart from the timing. One call loads and compiles what the
  case needs; the second call is measured.
- "Added by the call" is the peak minus the memory before the call. "Whole process" also holds Python, the libraries and
  the input data.

Check against known allocations, in MiB:

| allocation | peak memory | `tracemalloc` |
| --- | --- | --- |
| nothing | 0.0 | 0.0 |
| 200 MiB numpy array | 199.9 | 200.0 |
| 200 MiB array inside numba | 199.9 | 200.0 |
| 2 million GEOS points | 427 | 153 |
| 200 MiB numpy array, after an 800 MiB call in the same process | 199.8 | 200.0 |

## How stored results are told apart

Every stored result names its run: date, CPU, cores, RAM, system, Python version and commit. A new run replaces the
results of the cases it runs and keeps all others. Each performance page lists the runs behind its numbers and says so
when more than one machine contributed. A case that fails or is killed keeps its earlier result and is listed on the
page.

## Workflow run on the branch

Run 52040125235 succeeded: 164 cases, all timed and measured, none failed, in 57 minutes. Runner: AMD EPYC 9V45,
4 cores, 16 GiB. The run found one error on a performance page: the table of splitting strategies of the proportional
page read its case names the wrong way round, which the PR fixes.

## Example numbers from that run

| case | run time (s) | added by the call (MiB) | whole process (MiB) |
| --- | --- | --- | --- |
| flow, US states, grid 256 | 0.16 | 9 | 388 |
| flow, US states, grid 512 | 0.23 | 22 | 403 |
| flow, US states, grid 1024 | 0.54 | 77 | 464 |
| flow, US states, grid 2048 | 1.90 | 293 | 705 |
| flow, congressional districts, grid 2048 | 2.19 | 300 | 725 |
| Voronoi raster, US states | 0.88 | 23 | 367 |
| Voronoi raster, congressional districts | 7.69 | 197 | 557 |
| Voronoi on the sphere, world | 3.95 | 382 | 785 |
| dot density, districts, 1000 dots | 2.73 | 146 | 507 |
| compaction on the sphere, world | 31.36 | 144 | 553 |
