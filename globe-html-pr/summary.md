---
title: "to_globe_html: a rotatable globe of any cartogram (globe views, stage S2)"
description: One HTML page with a globe that turns, zooms and shows values on pointing.
kind: pr
pr: 253
url: https://github.com/bright-fakl/carto-flow/pull/253
issue: 89
topic: infra
project: carto-flow
branch: feat/globe-html
base: feat/plot-globe
date: 2026-12-10 20:00
before: static globe views only
after: feat/globe-html
related: globe-visualization-proposal, plot-globe-pr
inputs: Natural Earth world countries (bundled).
---

## Try the pages

- [Flow cartogram by population](globe_flow.html)
- [Symbols of Africa, dark style](globe_symbols.html)
- [Dot density](globe_dots.html)

## Figures

figure: fig_pages.png — Screenshots in headless Chromium: flow cartogram, view near the south pole, symbols in the dark style, dot density, and the values shown on pointing. make_figures.py makes the pages; the screenshots were taken separately.

## Behavior

- Drag to turn, wheel to zoom, point at a region to read its values (`tooltip=` selects the columns).
- The data is in the file. d3 7.9.0 comes from cdn.jsdelivr.net with an integrity hash; without network the page shows a message.
- Coordinates are rounded to about 1 km. The world flow cartogram is a 1.8 MB file.
- Not checked: touch devices, other browsers than Chromium, and the inline display in a running notebook.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).

The import that broke `import carto_flow` once PR 254 was merged is fixed.
