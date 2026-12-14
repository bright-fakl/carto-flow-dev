---
title: Advice in the error for results beyond the outline of a map
description: The error for results that cannot be returned in the input coordinate system now says what to do. Check the message, and note that input given in the projection returns shapes off the map without any error.
kind: pr
pr: 284
url: https://github.com/bright-fakl/carto-flow/pull/284
related: tiles-outline-prototype
issue: 280
topic: symbol
project: carto-flow
branch: fix/projection-outline-error
base: main
date: 2026-12-13 23:00
before: main @ 61511f7
after: fix/projection-outline-error
inputs: world countries (bundled) and two constructed squares at longitude 180
---

## Change

- With input in another coordinate system than the computation, shapes outside the outline of the map have no
  coordinates there. Converting them raises, as before: on `to_geodataframe()` and the like for the flow, Voronoi and
  symbol cartograms, inside the call for the others.
- The message now names what to do: give the input in the projection of the computation, or use
  `projection="sphere"`.
- Vertices outside only by rounding are converted: an unmoved world map no longer fails for Fiji, Russia and
  Antarctica.

No figures, because no computed shape changes. Figures of the shapes outside the outline are on the
[tiles page](../tiles-outline-pr/).

## Judgement

- Shapes outside the outline are not places on the earth. Input given in the projection of the computation returns
  them without any error, and `to_crs` on such a frame moves them to other places on the earth without failing. The
  advice in the message leads there.

## Verification

Full test suite on the branch with the tile limit on top: 2870 passed, 2 skipped, 4 xfailed. mypy and pre-commit
pass.
