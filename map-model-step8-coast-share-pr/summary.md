---
title: "Map model, step 8: coast share on the joined borders"
description: The coast floor measures the share of coast on the borders that the compaction computes with
kind: pr
pr: 464
url: https://github.com/bright-fakl/carto-flow/pull/464
topic: infra
project: carto-flow
branch: fix/coast-share-joined-borders
base: fix/compaction-junction-border
date: 2026-12-24
related: map-model-plan, map-model-step8-junction-pr
before: share of coast from the union of the input polygons
after: share of coast from the edges that only one region uses
inputs: US states with identical and with slightly different copies of the borders; world countries
---

## The change

`coast_floor` keeps a share of the input coast. Where the two copies of a border differed in the last digits, the union
of the polygons did not match them and the border counted as coast.

Strength 1, coast weight 0, coast floor 1. Input, before and after, with the input outline in black.

![US states](jitter.png)

## Measures

| Input | share of coast, before | after |
|---|---|---|
| US states, copies shifted by up to 1 cm (mean error) | 0.37 | 0.002 |
| US states, identical copies | exact | exact |
| Israel (world countries) | 0.239 | 0.209 (correct) |

- Results without a coast floor are unchanged.
- Where neighbors overlap or leave gaps wider than the tolerance for joining them (about 0.5 m for US states), that
  stretch now counts as coast, as it does for the rest of the compaction.

## Left as it is

Joining rounds coordinates to a grid, so two points closer than the tolerance can stay separate. The shifted states have
312 such pairs, and the compaction warns that it stopped early, with and without a floor.
