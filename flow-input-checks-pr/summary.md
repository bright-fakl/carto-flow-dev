---
title: morph_geometries rejects input that has no cartogram
description: All-zero values, empty or null geometries and point regions with a value now raise instead of stalling. Accepted input is unaffected.
kind: pr
pr: 288
url: https://github.com/bright-fakl/carto-flow/pull/288
topic: flow
project: carto-flow
branch: fix/flow-input-checks
base: main
date: 2026-12-14 14:00
before: main @ 1356de3
after: fix/flow-input-checks @ d0b0a5e
inputs: two squares with an empty, null or point third region, and all values zero
---

## Change

| input | before | after |
|---|---|---|
| all values zero, also through `create_flow_cartogram` | runs, stalls with NaN errors | `ValueError` |
| empty geometry | runs; the result differs from run to run, at times with errors above 100% on the other regions | `ValueError` |
| region collapsed to a point, value not zero | stalls | `ValueError` |
| region collapsed to a point, value zero | accepted | accepted |

The empty and point cases already raised in `create_flow_cartogram`; only `morph_geometries` accepted them. Results for
accepted input do not change, so there are no figures.

## Verification

2889 passed, 2 skipped, 4 xfailed; mypy and pre-commit pass.
