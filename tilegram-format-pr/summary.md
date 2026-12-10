---
title: "Tilegram format 1.0 after review"
description: The format, reading and documentation changes of the tilegram decisions, stacked on from_tilegram; one set of validity rules, GeoJSON rings, no layout or drawing fields, and a format specification page.
kind: pr
pr: 259
url: https://github.com/bright-fakl/carto-flow/pull/259
topic: symbol
project: carto-flow
branch: feat/tilegram-format
base: feat/from-tilegram
date: 2026-12-10 23:59
before: feat/from-tilegram
after: feat/tilegram-format
related: tilegram-format-1-0-decisions, from-tilegram-pr, save-values-pr
inputs: US states without AK and HI on a hexagon lattice; test grids and hand-written documents.
---

## Change

All items of [tilegram-format-1-0-decisions](../tilegram-format-1-0-decisions/) under format changes, carto-flow changes and documentation. No public API is added beyond what that page lists.

## Before

![before](fig_before.png)

## After

![after](fig_after.png)

`from_tilegram` draws full tiles, so its symbols are 10 % larger in area than the computed ones, which keep the 5 % spacing. `apply_tilegram` keeps the symbols of the cartogram. The document loses `constraints`, `window` and `scale` (32 to 28 kB).

## After the specification test

Changes decided in [tilegram-format-1-0-decisions](../tilegram-format-1-0-decisions/) ("After the specification test"):

- The format has no rule for the number of pieces. `from_tilegram` counts only land large enough for a tile, with the same function as the layout.
- `apply_tilegram` accepts any tile of the lattice. A tile outside the tile set adds the cells around the assigned tiles to it, up to 200,000 tiles. Assignments inside the tile set are handled as before.
- A valid document that cannot be applied raises "apply_tilegram cannot apply this tilegram document", not "Invalid tilegram document".
- Validity: a reference shape naming an unknown group is rejected; `producer` fields must be text; area and determinant have a stated tolerance of 1e-9; the schema ties the form of a tile reference to the lattice type.
- Wording: adjacency, touching, holes, editing, refusing large documents and versions.

## Interpretations

1. **Both checks count in the metrics.** `n_split_groups` counts split regions plus split contiguous groups of two or more regions; `n_stray_tiles` counts each stray tile once.
2. **Pieces.** Decided: only land large enough for a tile.
3. **Group outlines.** Decided with 2: a group's land is its own shapes, else those of its members, split as the layout splits it. The 5 % tolerance is gone.
4. **Sizing column** is `size`, else `tile_count`.
5. **A document without any assigned tile** loads.
6. **`title`** is not kept by `from_tilegram`.
7. **`apply_tilegram`** does not take over the `contiguous` flag of the document.
8. **Validity.** Decided: unknown group in a shape is invalid.
9. **`shapes` and `href`.** To make text and schema agree without a new reason to reject, a reference may have either or both.
10. **Published schema.** `docs/schema/tilegram.schema.json` is now a copy of the packaged file (a test compares them), not a symlink, so the link also works in the repository view.

## Not done

- Nothing is merged. The stack does not contain the newest `main` (#240).
