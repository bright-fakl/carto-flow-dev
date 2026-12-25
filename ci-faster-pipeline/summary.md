---
title: Faster CI
description: Tests run in parallel, pull requests test Python 3.10 and 3.13, superseded runs are cancelled; a run takes 16 instead of 24 to 30 minutes
kind: pr
pr: 462
url: https://github.com/bright-fakl/carto-flow/pull/462
topic: infra
project: carto-flow
branch: ci/faster-pipeline
base: main
date: 2026-12-24
---

## Changes

- Test jobs run with pytest-xdist, one process per core, one thread each.
- Pull requests test Python 3.10 and 3.13; pushes to main test 3.10 to 3.13.
- A new push to a pull request cancels the previous run.
- Coverage is collected on 3.13 only.

## Times

| job | before | first run of this PR |
|---|---|---|
| whole run | 24 to 30 min | 16 min |
| tests, Python 3.10 | 21 min | 7 min |
| other test jobs | 11 to 22 min | 6 to 8 min |
| docs check (unchanged) | 10 to 14 min | 10 min |

One run only. The docs check is now the longest job.

## Trade-off

A failure specific to Python 3.11 or 3.12 shows only after merging.
