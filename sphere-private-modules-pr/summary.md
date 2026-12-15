---
title: "Sphere cartograms: one globe module, private flow sphere module (G16, part 3)"
description: Module layout only; no change in behavior.
kind: pr
pr: 303
url: https://github.com/bright-fakl/carto-flow/pull/303
topic: infra
project: carto-flow
branch: chore/sphere-private
base: fix/sphere-large-regions
date: 2026-12-15 19:00
before: fix/sphere-large-regions @ 9d79468
after: chore/sphere-private @ ee923be
inputs: none; no change in behavior
---

## Changes

- `carto_flow.globe` holds both `plot_globe` and `to_globe_html`; `carto_flow.globe_html` is removed. The imports from `carto_flow` are unchanged.
- `carto_flow.flow_cartogram.sphere` becomes `_sphere`. It no longer re-exports the plane helpers, which are imported from `geo_utils.plane`.
- `Layout.input_frame`, also listed for this step, no longer exists.

Neither module was part of a release, so there are no compatibility names.

There are no figures: the change does not affect any result. The full test suite and the strict documentation build pass.
