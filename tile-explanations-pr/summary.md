---
title: "Tiles layout: explanations in docstrings, comments and the docs page"
description: Follow-up to the merged tiles stack. No behavior change; the code carries explanations of what is computed and how, and the explanation page is rewritten for readers new to the subject.
kind: pr
pr: 221
url: https://github.com/bright-fakl/carto-flow/pull/221
topic: symbol
project: carto-flow
branch: docs/tiles-explanations
base: main
related: tile-single-assignment-pr, tile-adjacency-pr, tile-size-pr
date: 2026-12-06 16:47
before: main at 320d51b (PRs 210, 215, 216, 217 merged)
after: docs/tiles-explanations
---

Draft PR 221, the explanation follow-up (A4c of the master plan). It has no figures; the review is a reading review.

## What changed

- Module docstrings for the six `layouts/tiles` modules, each with the idea of the stage and its steps.
- Docstrings for helpers that had none, and comments next to the steps of the annealing, allocation, transport, repair and result-building code.
- `docs/explanations/symbol-cartogram-tile-layout.md` rewritten: a terms table, plain descriptions of simulated annealing, optimal transport, the reserve, and the swap and chain repairs, and worked numbers for the tile cost, `compactness` and the tile split of a far part.

## Corrections found while checking the text against the code

- The land term of the tile cost is 1.5 x (1 - 2 x own + 2 x other): -1.5 over the region's own land, +1.5 over water, +4.5 over another land part. The old text said "reward up to 1.5".
- Chain moves use up to four units (`_CHAIN_DEPTH = 4`), not three.

## Checks

`ruff` clean, 89 tiles tests pass, `mkdocs build -s` passes.

## To review

Whether a reader with no background can follow each stage, and whether the worked numbers help. Places that stay hard to follow are worth marking.
