---
title: "from_tilegram: a cartogram from a tilegram document"
description: SymbolCartogram.from_tilegram builds a cartogram from a document of any producer, with a periodic or explicit lattice; round trip of carto-flow documents gives the same tiles and metrics.
kind: pr
pr: 250
url: https://github.com/bright-fakl/carto-flow/pull/250
topic: symbol
project: carto-flow
branch: feat/from-tilegram
base: feat/tile-save-load
date: 2026-12-10 14:00
before: feat/tile-save-load
after: feat/from-tilegram (one commit)
related: tilegram-document-pr, tile-save-load-pr
inputs: US states without AK and HI on hexagon and triangle lattices; a hand-written lattice of octagons and squares without a window; a hand-written explicit lattice.
---

## Change

- `SymbolCartogram.from_tilegram(document)` builds a cartogram from the document alone; only the required fields have to be present.
- Each symbol is its tile polygon. Input geometry comes from `references`; without it there is no displacement and `n_land_holes` is None.
- `to_tilegram` returns the source document with the current assignment and every other field unchanged. `apply_tilegram` and save/load work.
- No change to the document format.

## Documents of carto-flow

![states](fig_states.png)

The counts `regions_correct`, split, stray, pocket, hole and land hole are equal for the computed and the loaded cartogram, and the symbols differ by at most 3.4e-13 of their area (`checks.txt`).

## Documents from another producer

![external](fig_external.png)

Octagons and squares: the four squares of region C touch only through octagons, so C counts as split, and the empty middle tile counts as a hole.

## Decisions

- Fixed tile counts that the assignment does not meet are rejected; the count stays in the format.
- A cartogram from a document supports `to_tilegram` and `apply_tilegram`.
- `layout_type` is `"tilegram"`.

## Not covered

- A reference given by `href` is not read.
- Without a window, the lattice is the box of cells around the assigned tiles, two cells wider on each side.

## Checks

Symbol cartogram tests: 507 passed. ruff and mypy pass.
