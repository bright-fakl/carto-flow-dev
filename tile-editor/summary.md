---
title: "Tile map editor for reference layouts"
description: Editor in which hand-drawn reference tile maps were made and saved as versions; the starting layouts come from export.py, the saved maps were the ground truth of the tile layout studies.
kind: exploration
topic: symbol
project: carto-flow
related: tilegram-format-proposal
date: 2026-12-03 12:18
status: led-to
closed: 2026-12-06 00:45
---

## What it was

A published artifact (not in this repository) for moving tiles on a hexagon lattice by hand and saving reference versions in the artifact database (collection `refs`). `export.py` writes the study maps and starting layouts to `data.json`: coordinates in tile steps, cells axial `(q, r)`.

The maps drawn in it are analyzed in tile-references.

## Outcome (2026-12-06)

The editor is replaced by the generic tilegram editor and its document format; see tilegram-format-proposal. Only `export.py` and `data.json` are kept here.
