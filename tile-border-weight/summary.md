---
title: "Tiles layout: weighting a lost border"
description: Four ways to derive the weight of a lost border from the shared length, tested because a very small region (DC) places Virginia south-west of West Virginia. None is a clear improvement; carto-flow#215 is unchanged.
kind: exploration
topic: symbol
project: carto-flow
related: tile-single-assignment-pr, tile-direction
date: 2026-12-05 23:00
before: carto-flow#215; weight from the share of the shorter outline, full from a quarter
after: not adopted; mean of both shares, geometric mean of the outlines, share of the longer outline
inputs: 33 single-tile maps (756 regions); 11 of them with figures against hand-drawn references (8 maps have references); hexagon lattice.
outcome: No weight rule for a lost border was clearly better than the current one; carto-flow#215 is unchanged.
status: no-action
closed: 2026-12-06 00:32
---
## Cause that prompted the test

Without DC, Virginia sits south-east of West Virginia. DC borders Virginia and Maryland only, and both borders get the maximum weight 4.0 (Virginia-Maryland 2.2, Virginia-North Carolina 3.0). Forcing Virginia south-east with DC present costs 49.4 against 49.2: nearly a tie. 48 runs at 50,000 and 500,000 moves per region found nothing below 49.2.

## Weights and Virginia

| border share | DC-VA | DC-MD | VA-MD | VA-NC | WV-VA | Virginia seen from West Virginia |
|---|---|---|---|---|---|---|
| shorter outline (215) | 4.0 | 4.0 | 2.2 | 3.0 | 4.0 | south-west |
| mean of both shares | 4.0 | 4.0 | 2.1 | 2.8 | 4.0 | south-west |
| geometric mean of outlines | 1.8 | 2.6 | 2.1 | 2.8 | 4.0 | south-west |
| longer outline | 1.1 | 1.3 | 2.0 | 2.6 | 3.8 | south-east |

The mean of both shares leaves DC at the maximum: its own share is large enough to reach the cap alone.

## Measures

| | shorter (215) | mean | geometric | longer |
|---|---|---|---|---|
| maps changed (of 33) | - | 8 | 11 | 15 |
| neighbor pairs touching | 82.2% | 81.7% | 81.4% | 81.5% |
| shared border length kept | 87.5% | 87.5% | 87.2% | 87.3% |
| pairs with a very small region (of 128) | 116 | 114 | 114 | 108 |
| other pairs (of 1369) | 1114 | 1109 | 1105 | 1112 |
| touching pairs more than 60 degrees off | 4.6% | 4.3% | 3.9% | 3.6% |
| boxed-in coasts (11 maps) | 7 | 7 | 6 | 5 |
| coasts open on the wrong side | 12 | 12 | 11 | 8 |
| peninsula tips lost | 10 | 10 | 9 | 4 |
| false contacts | 170 | 177 | 178 | 181 |
| within one tile of references | 93.7% | 92.9% | 92.9% | 93.5% |
| contact overlap with references | .619 | .616 | .614 | .615 |

Very small: area below a tenth of the median of the map. Split land masses, cut-off regions, lone regions and holes are equal in all four.

## What the longer outline changes

- US states: Virginia is south-east of West Virginia. Regained borders: VA-MD, VA-NC, NC-TN, GA-NC, GA-TN, TX-AR, ID-MT. Newly lost: NY-CT, CT-MA, AR-TN, OH-KY, MN-IA, MT-SD. Connecticut moves next to Delaware, away from New York and Massachusetts.
- Asia: closer to the reference (81% to 87% within one tile); the United Arab Emirates sits by Oman; no lost peninsula tips (from 4).
- Very small regions keep fewer of their neighbors (116 to 108 pairs).

## Figures

Maps whose layout changes under at least one variant.

![states](fig_states.png)
![asia](fig_asia.png)
![europe](fig_europe.png)
![africa](fig_africa.png)
![ca](fig_ca.png)
![fl](fig_fl.png)
![s-america](fig_s-america.png)
![pa](fig_pa.png)
![Illinois districts](fig_cd_Illinois.png)
![Ohio districts](fig_cd_Ohio.png)
![Virginia districts](fig_cd_Virginia.png)
![Arizona districts](fig_cd_Arizona.png)
![New Jersey counties](fig_co_New_Jersey.png)
![Washington counties](fig_co_Washington.png)
![South Carolina counties](fig_co_South_Carolina.png)

## Limits

- Only the weight rule was varied; the full-weight share (a quarter) stayed, so rules that give smaller shares also lower the weight of borders against the other terms.
- District and county maps in the figures are labeled by row number or a shortened name.

Scripts: `variant.py`, `measure.py`, `figs.py`, `run_new.py`, `cmp_new.py` (run from the 210 checkout); values in `measures_*.txt` and `*.json`.

## Outcome (2026-12-06)

No weight rule for a lost border was clearly better than the current one; carto-flow#215 is unchanged.
