---
title: "A later plot_globe layer draws above the borders of an earlier one"
description: All layers and their borders share one zorder, so they draw in the order they were added.
kind: pr
pr: 261
url: https://github.com/bright-fakl/carto-flow/pull/261
topic: infra
project: carto-flow
branch: fix/globe-layer-order
base: main
date: 2026-12-11
before: main at 6906edc
after: fix/globe-layer-order
related: plot-globe-pr
inputs: Natural Earth world countries (bundled); population symbols of Africa over the world.
---

## Problem

Polygons were drawn at zorder 1 and their borders at zorder 1.1. On a second call on the same axes, the borders of the first layer were drawn over the polygons of the second.

## Figures

figure: fig_layers.png — Population symbols of Africa over the world countries. Before: country borders cross the symbols. After: the symbols cover them.

## Change

All layers and borders use zorder 1; matplotlib draws them in the order they were added. Points were at zorder 2 before, so polygons drawn after points now cover the points. A zorder passed by the caller applies as before.

## Checks

The new test covers regions and points in both positions; two of its four cases fail on main. `tests/test_globe.py` and `tests/test_globe_continent.py` pass (32 tests). The full suite was not run locally.
