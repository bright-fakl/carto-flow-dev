---
title: "Polygon component detection with island linking"
description: Landmasses are found from single polygons, with nearby islands linked; nothing uses it yet.
kind: pr
pr: 278
url: https://github.com/bright-fakl/carto-flow/pull/278
topic: flow
project: carto-flow
branch: feat/polygon-components
base: refactor/geo-utils-components
date: 2026-12-13 19:50
related: flow-combined-prescale-study
after: feat/polygon-components @ c617784
---

Each color is one component. Polygons that share a border are one landmass; polygons of one region are linked when the gap
is below 0.04 x sqrt(total land area); a small leftover set stays with its region's largest polygon. No existing result
changes. The restriction of the third rule to pieces whose nearest neighboring land belongs to the same region is deferred.

The grouping matches the prototype's on both maps: 6 components for the US, 33 for the world in Mollweide, 32 on the sphere.
Colors repeat after 20 components.

figure: components_us.png — US, 6 components.
figure: components_world.png — World (Mollweide), 33 components.
