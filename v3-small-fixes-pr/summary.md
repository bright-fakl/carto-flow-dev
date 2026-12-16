---
title: "Water landmarks with pre-scaling, animation error text, method description"
description: A warning for landmarks that pre-scaling does not move, a clearer exception for animations across a pole, and corrected descriptions of the flow method.
kind: pr
pr: 314
url: https://github.com/bright-fakl/carto-flow/pull/314
topic: flow cartogram
project: carto-flow
branch: fix/v3-small-fixes
base: main
date: 2026-12-15
before: No warning for water landmarks with prescale; animation error led with repair-crossings; docs called the method Gastner-Newman diffusion.
after: A warning that suggests "flow"; animation error leads with interpolation="nearest"; docs describe a Poisson-potential flow.
inputs: Two squares with a point or line landmark in the gap, on the plane and on the sphere.
---

No cartogram results change, so there are no figures.

## Landmarks in water (issue 135)

New `UserWarning` with `component_scaling="prescale"`:

> 1 of 1 landmarks lie partly or entirely outside every geometry. component_scaling='prescale' moves only the points inside a geometry, so these landmarks do not follow the scaling of their landmass. Use component_scaling='flow' for landmarks in water.

| landmark | plane | sphere |
|---|---|---|
| point inside a region | no warning | no warning |
| point between the regions | warning | warning |
| line from a region into the water | warning | warning |

## Animation error (issue 274)

Before:

> Linear interpolation needs keyframes with the same vertices, but the keyframes have different numbers of vertices or rings (a flow cartogram with validity='repair-crossings' inserts vertices). Give the keyframes equal vertex sets with carto_flow.flow_cartogram.align_vertices, or lift the geometries of one cartogram with Cartogram.lift_geometries; interpolation='nearest' needs neither.

After:

> Linear interpolation needs keyframes with the same vertices, but the keyframes have different numbers of vertices or rings. Use interpolation='nearest', which works with any keyframes. Vertices differ for a flow cartogram on the sphere with a region that starts or stops going around a pole, and for a flow cartogram with validity='repair-crossings', which inserts vertices; for the latter, carto_flow.flow_cartogram.align_vertices or Cartogram.lift_geometries give equal vertex sets.

## Method description

| where | before | after |
|---|---|---|
| algorithm page | follows Gastner and Newman's diffusion method | Poisson-potential flow, related to the 2004 and 2018 methods, neither of the two |
| comparison page, carto-flow | diffusion (Gastner and Newman), FFT solver | density-equalizing Poisson flow, FFT solver |
| comparison page, go-cart | diffusion (Gastner and Newman), C++ | fast flow-based method of Gastner, Seguy and More (2018), C++ |
| README, docs home, reference, gallery examples | diffusion-based algorithm | density-equalizing flow |
