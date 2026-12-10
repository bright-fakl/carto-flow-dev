---
title: "save() keeps dates, periods and tuple labels"
description: SymbolCartogram.save and load work with datetime, date and timedelta columns and with datetime, period and tuple index labels.
kind: pr
pr: 260
url: https://github.com/bright-fakl/carto-flow/pull/260
topic: symbol
project: carto-flow
branch: fix/save-datetime-labels
base: main
date: 2026-12-10 23:45
before: main at ee70949
after: fix/save-datetime-labels (one commit)
related: tile-save-load-pr, tilegram-format-pr
inputs: six boxes with each kind of column and index.
---

## Change

Closes [#258](https://github.com/bright-fakl/carto-flow/issues/258). No drawing or computed result changes, so there are no figures.

| input | before | after |
|---|---|---|
| datetime column, with or without time zone, with missing values | `TypeError` | kept |
| date or timedelta column | `TypeError` | kept |
| datetime or period index | `TypeError` | kept |
| tuple index (`MultiIndex` or tuple labels) | `ValueError` | kept, with level names |

Files saved before load as before.

## Merging with PR 247

Both change `save()`. The second one to be merged has a conflict in `result.py`, and `layouts/tiles/_persist.py` of 247 must use the same encoding for the index of the region table, or a tile layout with such labels still fails. The change was tried on top of PR 250: [merge-with-247.patch](merge-with-247.patch), and 100 save, load and tilegram tests passed with it.

## Checks

Full test suite: 2439 passed, 2 skipped, 4 xfailed. pre-commit, mypy and deptry pass.
