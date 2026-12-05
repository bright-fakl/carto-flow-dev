---
pr: 214
title: Arkansas in the West South Central census division
description: STATE_DIVISIONS moves Arkansas from East South Central to West South Central; compare the division map and the mosaic layouts grouped by Division.
url: https://github.com/bright-fakl/carto-flow/pull/214
kind: pr
topic: data, symbol
base: main
branch: fix/arkansas-census-division
date: 2026-12-04 21:45
before: main @ 78cbf59
after: fix/arkansas-census-division @ 06e88c1
inputs: bundled ACS 2020 census (contiguous, population), states and congressional districts; MosaicLayout(spacing=0.08) with group_by="Division".
---

## Change

`STATE_DIVISIONS` assigned Arkansas (FIPS `"05"`) to East South Central. It now assigns West South Central. The five region and division mappings were compared with the Census Bureau file `state-geocodes-v2020.xlsx`; Arkansas was the only difference. The bundled data files hold no `Division` column, so none is regenerated.

The "before" panels use the same data with the `Division` value of Arkansas set back to East South Central.

## Division map

![division map](fig_division_map.png)

| 2020 population, contiguous states | before | after |
|---|---|---|
| East South Central | 22,121,114 | 19,109,241 |
| West South Central | 37,249,400 | 40,261,273 |

## Mosaic layout of states, grouped by division

![states mosaic](fig_mosaic_states.png)

## Mosaic layout of congressional districts, grouped by division

![districts mosaic](fig_mosaic_districts.png)
