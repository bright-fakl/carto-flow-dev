---
title: "Compaction: overflow warnings with zero targets, warning for flow results"
description: compact_coverage ends an area correction at the first iteration that does not reduce the largest area error, and the large-change warning names the flow cartogram; comparison of main, the earlier size limit and rejected variants.
kind: pr
pr: 551
url: https://github.com/bright-fakl/carto-flow/pull/551
topic: compaction
project: carto-flow
branch: fix/compaction-zero-warnings
base: main
date: 2027-01-02
related: compaction-zero-values
---
The area correction reuses the factorization of its start. Far from the start it can diverge or stall. On `main` it
ran all 12 iterations, up to overflow. It now ends at the first correction that does not reduce the largest absolute
area error; that correction is dropped. If it was the first one, the step is refused. No size limit or constant is
involved. The stop test is unchanged: relative error below 1e-7. Both look at the parts that have a constraint row; a
part without a free vertex has none.

Columns: input outlines, flow cartogram, `main`, first version of the pull request (size limit), the strict variant
(refuse the step), this version.

![Four zero-value cases in all versions](versions.png)

Flow cartogram output compacted with its original targets (EPSG:5070 for the US). Each cell is `main` / first version
of the pull request (size limit) / this version.

| zero states | largest area error, nonzero states | mean compactness | run time (s) | overflow warnings on `main` |
|---|---|---|---|---|
| 4 | 0.0055 % / 0.0002 % / 0.0002 % | 0.565 / 0.566 / 0.562 | 45 / 48 / 15 | 10 |
| 5 | 0.000001 % / 0.0002 % / 0.000001 % | 0.559 / 0.560 / 0.559 | 35 / 17 / 19 | 7 |
| 12 | 0.000002 % / 0.000004 % / 0.000004 % | 0.555 / 0.562 / 0.563 | 20 / 22 / 21 | 0 |
| 12, all 51 states | 0.30 % / 0.30 % / 0.30 % | 0.600 / 0.602 / 0.589 | 42 / 27 / 16 | 6 |

Difference of each region from `main` (area of the symmetric difference over the region's area), this version:
median 2.2 %, 2.7 %, 2.5 % and 5.6 % in the four rows; largest 27 %, 33 %, 12 % and 27 %. All outputs are valid and no
region with a target is empty. The overlap between regions is below 0.012 % of the total area in all three versions.

Area preservation (US contiguous, all 51 states, South America, Europe) and flow cartograms without zero values
(all 51 states, South America, Europe) give identical borders in all versions.

Steps refused because the area correction failed:

| zero states | continuation steps: refused / tried | energy descent: refused corrections |
|---|---|---|
| 4 | 94 / 274 | 0 of 1699 |
| 5 | 31 / 162 | 0 of 1928 |
| 12 | 200 / 666 | 0 of 1921 |
| 12, all 51 states | 283 / 1046 | 0 of 1815 |

## Variants that were rejected

- Refusing the whole step when any correction does not reduce the largest relative error: the 12 states case on all 51
  states ends with 37 states off by up to 133 %, and the 4 and 12 state cases are hardly compacted. A correction often
  reduces the error once and then stalls, and the step that had made progress is lost.
- Keeping the corrections that reduce the largest relative error: on all 51 states the result overlaps itself by
  0.5 % of the total area. Regions that are to shrink away have tiny targets and dominate a relative error.
- The same, leaving the regions that shrink away out of the error: overlap 4.6 % on all 51 states, and overflow
  warnings remain in two cases.
