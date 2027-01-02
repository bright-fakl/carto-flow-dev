---
title: "Master plan: what is left for carto-flow 3.0.0"
description: Every open PR, issue, decision and report, in dependency order, with links; the single place to see what is outstanding.
kind: proposal
status: open
topic: infra
project: carto-flow
date: 2026-12-11
related: remove-grid-mosaic-proposal, tilegram-format-proposal
---

State on 2026-12-22 for sections 1 and 2; the tables of section 3 and later date from 2026-12-14 where not marked. This page lists only what is still to be done. Completed work and decisions already made are at the end (sections 9 and 10). Nothing is merged without an explicit decision of the owner. The page is edited in place.

## How to read this page

- Sections 1 to 8 hold open items only. "Needs" says what blocks the item; "Owner" is who must act next (you or Claude).
- Release target: carto-flow 3.0.0.

## 1. Waiting for you

- Say when the `tilegram-editor` repository starts (section 3, D3).

## 2. Order to the release

```
feature work (below)
 -> web tool study (#92; the release does not wait for the tool)
 -> code audit (#389), test audit (#390), documentation audit (#391)
 -> flow comparison (#312)
 -> benchmarks (#113; check #235)
 -> migration guide and CHANGELOG review (#392)
 -> Update Benchmarks workflow -> release 3.0.0
```

Decided 2026-12-22, may be revisited:

- **isotile (decided 2026-12-26):** the code, test and documentation audits include isotile. Release isotile 0.1.1 before carto-flow 3.0.0 and require it in carto-flow. Released 2026-12-26 (on PyPI); requirement raised in [497](https://github.com/bright-fakl/carto-flow/pull/497), merged.
- **Feature work in 3.0.0:** [#311](https://github.com/bright-fakl/carto-flow/issues/311) tiles on the sphere (tilegram export and plotting, then automatic sphere selection), [#235](https://github.com/bright-fakl/carto-flow/issues/235) compaction run time (closed 2026-12-22), [#359](https://github.com/bright-fakl/carto-flow/issues/359) region collapsed to a point, [#358](https://github.com/bright-fakl/carto-flow/issues/358) packing gate distance (done 2026-12-22), [#380](https://github.com/bright-fakl/carto-flow/issues/380) point input documentation (done 2026-12-22). Also: `expansion=None` default of the packing layout ([PR 395](https://github.com/bright-fakl/carto-flow/pull/395)). 311: `plot_tiling` on the sphere merged ([PR 396](https://github.com/bright-fakl/carto-flow/pull/396)); [tilegram design](https://bright-fakl.github.io/carto-flow-dev/sphere-tilegram-design/) approved and merged ([PR 478](https://github.com/bright-fakl/carto-flow/pull/478)); closed 2026-12-25. [#401](https://github.com/bright-fakl/carto-flow/issues/401) animations on a turning globe (after PR 399 and the animation frame follow-up). [#365](https://github.com/bright-fakl/carto-flow/issues/365) boxes on the sphere (added 2026-12-23, D-24). [#408](https://github.com/bright-fakl/carto-flow/issues/408) prescale without overlap (added 2026-12-23, D-27). [#410](https://github.com/bright-fakl/carto-flow/issues/410) equal vertices for sphere states (added 2026-12-23, D-28). [#414](https://github.com/bright-fakl/carto-flow/issues/414) grid resolution warning on the sphere (added 2026-12-23, D-31).
- **Map model in 3.0.0** (decided 2026-12-23): full implementation of the [map model with today's grid](https://bright-fakl.github.io/carto-flow-dev/sphere-map-model-grid/), with shortest-path edges on the sphere and compaction support, before the audits. The [gridless flow prototype](https://bright-fakl.github.io/carto-flow-dev/sphere-clean-slate-design/) is kept as a possible limited-feature algorithm later; the default method stays. Issues: [#419](https://github.com/bright-fakl/carto-flow/issues/419), [#420](https://github.com/bright-fakl/carto-flow/issues/420), [#421](https://github.com/bright-fakl/carto-flow/issues/421), [#422](https://github.com/bright-fakl/carto-flow/issues/422), [#423](https://github.com/bright-fakl/carto-flow/issues/423), [#424](https://github.com/bright-fakl/carto-flow/issues/424); bug [#426](https://github.com/bright-fakl/carto-flow/issues/426) also in 3.0.0. Progress 2026-12-24: steps 1 and 2 merged (PRs 428, 429); steps 3 and 4 merged (PRs 435, 437); steps 5 and 6 merged (PRs 441, 440), step 7 merged (PR 442); PR 450 (no overlaps on the sphere) merged; step 8 started 2026-12-25; remaining PRs 456-458 (merged), 461, 463, 464, 465; Voronoi results keep a map (PR 466, D-64 open), PR 467 for #468.
- **Later:** #361, #365, #381, #328 (PR 330 on hold), #90, #313, #317, #327, and the warning part of #380.

The threads (../threads/) hold the current state of each topic.

## 3. Work to do

### G. Sphere cartograms ([#89](https://github.com/bright-fakl/carto-flow/issues/89), 3.0.0)

Decisions: [sphere-3-0-decisions](https://bright-fakl.github.io/carto-flow-dev/sphere-3-0-decisions/). The first set of PRs (245, 246, 248, 251 to 254, 256, 257, 261) is merged.

| step | content | needs | owner |
|---|---|---|---|
| G13 | `projection=` on every cartogram type with the fallback rule, results in the input CRS, equal-area plots by default | PRs [267](https://github.com/bright-fakl/carto-flow/pull/267), [268](https://github.com/bright-fakl/carto-flow/pull/268), [269](https://github.com/bright-fakl/carto-flow/pull/269) merged | done |
| G14 | sphere mode of the packing and centroid layouts ([study](https://bright-fakl.github.io/carto-flow-dev/sphere-packing-study/)); reuses the input and drawing code of PR [255](https://github.com/bright-fakl/carto-flow/pull/255) (closed unmerged 2026-12-11, branch kept) | merged: PR [266](https://github.com/bright-fakl/carto-flow/pull/266) | done |
| G15 | flow solver near the poles, method M2 ([study](https://bright-fakl.github.io/carto-flow-dev/sphere-pole-study/)), about 600 lines | merged: PR [265](https://github.com/bright-fakl/carto-flow/pull/265) | done |
| [#280](https://github.com/bright-fakl/carto-flow/issues/280) results beyond the outline of a map | warning and error for shapes off the map merged ([284](https://github.com/bright-fakl/carto-flow/pull/284), [report](https://bright-fakl.github.io/carto-flow-dev/projection-outline-error-pr/)); tiles limited to the outline merged ([285](https://github.com/bright-fakl/carto-flow/pull/285), [report](https://bright-fakl.github.io/carto-flow-dev/tiles-outline-pr/)) | G13 | done |
| G16 | public helpers reduced, plain defects, regions larger than a hemisphere | merged 2026-12-15: [301](https://github.com/bright-fakl/carto-flow/pull/301) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-defects-pr/)), [302](https://github.com/bright-fakl/carto-flow/pull/302) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-large-regions-pr/)), [303](https://github.com/bright-fakl/carto-flow/pull/303) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-private-modules-pr/)) | nothing |
| G15b | flow sphere: landmarks (separate PR stacked on 265; decided 2026-12-11) | merged: PR [271](https://github.com/bright-fakl/carto-flow/pull/271) | done |
| G15c | flow sphere: `prescale_components`, also with landmarks and displacement coordinates: PRs [270](https://github.com/bright-fakl/carto-flow/pull/270), [276](https://github.com/bright-fakl/carto-flow/pull/276) | merged | done |
| G17 | Voronoi on the sphere | merged 2026-12-15: [305](https://github.com/bright-fakl/carto-flow/pull/305) input ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-voronoi-input-pr/)), [306](https://github.com/bright-fakl/carto-flow/pull/306) landmass warning and stall rule ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-voronoi-solve-pr/)), [307](https://github.com/bright-fakl/carto-flow/pull/307) run time ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-voronoi-speed-pr/)), [308](https://github.com/bright-fakl/carto-flow/pull/308) areas on the ellipsoid ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-voronoi-authalic-pr/)) | nothing |

### D. Tile editing

| step | content | needs |
|---|---|---|
| D3 | New repository `tilegram-editor`: generic editor, notebook, web app and MCP use cases; the host program can restrict the kinds of edit | nothing; starts when you say so |

### E. Release 3.0.0

| item | needs |
|---|---|
| Symbol benchmarks on `tiles` only (part of [#113](https://github.com/bright-fakl/carto-flow/issues/113)) | nothing |
| Compaction performance page, then close [#235](https://github.com/bright-fakl/carto-flow/issues/235) | PR [264](https://github.com/bright-fakl/carto-flow/pull/264) merged; then the benchmark workflow run |
| Migration guide and CHANGELOG review against everything merged since 3.0 work began | G13 to G17 |
| Code audit before 3.0.0: best practices across the packages (modularity, a check for overengineering (abstractions, options and hooks with one user, layers that only forward, generality that nothing uses), code reuse, duplication between layouts, planar and sphere paths and the cartogram types, layering and import structure, public versus internal API, naming and consistency, dead code, size of functions and modules, error handling); findings with proposed refactors; behavior-preserving refactors verified by bit-identical results; before the test and documentation audits, since refactors change both | all feature work |
| Test audit before 3.0.0: check every test for value (guards a behavior, would fail on a plausible regression) or obsolete (duplicates, tests of removed or internal details, tests that assert a defect); propose removals, no deletion without approval | all feature work |
| Documentation audit before 3.0.0: completeness and accuracy against the implementation (every public function, class, option and layout documented; signatures and defaults match; examples and notebooks run; how-tos, explanations and reference pages agree with the code; CHANGELOG and migration guide agree) | all feature work |
| Performance pages follow-up ([#113](https://github.com/bright-fakl/carto-flow/issues/113)): PR [275](https://github.com/bright-fakl/carto-flow/pull/275) (merged; one page per type, symbol, noncontiguous, dot density; [report](https://bright-fakl.github.io/carto-flow-dev/performance-pages-pr/)); sphere benchmarks merged: [310](https://github.com/bright-fakl/carto-flow/pull/310) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-benchmarks-pr/)) | the benchmark workflow run |
| Run the Update Benchmarks workflow (fills the Voronoi, proportional, compaction and component scaling sections); not before the release | the follow-up above; PR [300](https://github.com/bright-fakl/carto-flow/pull/300), which fixed the compaction case that needed a Census API key |
| Finish the flow comparison ([#312](https://github.com/bright-fakl/carto-flow/issues/312)): counties, shape distortion, feature table, fast flow decision | release work, after the studies |
| [#273](https://github.com/bright-fakl/carto-flow/issues/273) landmarks in `Cartogram.save`, merged: PR [315](https://github.com/bright-fakl/carto-flow/pull/315) ([report](https://bright-fakl.github.io/carto-flow-dev/save-landmarks-pr/)); [#220](https://github.com/bright-fakl/carto-flow/issues/220) save/load for Voronoi and noncontiguous results: PR [316](https://github.com/bright-fakl/carto-flow/pull/316) ([report](https://bright-fakl.github.io/carto-flow-dev/save-results-pr/)) | done |
| [#274](https://github.com/bright-fakl/carto-flow/issues/274) exception text for the pole case; [#135](https://github.com/bright-fakl/carto-flow/issues/135) warning for water landmarks with `"prescale"`; method descriptions in the docs: merged: PR [314](https://github.com/bright-fakl/carto-flow/pull/314) ([report](https://bright-fakl.github.io/carto-flow-dev/v3-small-fixes-pr/)) | done |
| [#209](https://github.com/bright-fakl/carto-flow/issues/209) nested group cartogram: [proposal](https://bright-fakl.github.io/carto-flow-dev/nested-cartogram-proposal/) | design agreed, split into eight pull requests in the issue. a (explode fix): PR [320](https://github.com/bright-fakl/carto-flow/pull/320) ([report](https://bright-fakl.github.io/carto-flow-dev/explode-overlap/)), merged. b (point input): PR [321](https://github.com/bright-fakl/carto-flow/pull/321) ([report](https://bright-fakl.github.io/carto-flow-dev/symbol-point-input/)), merged. c (landmarks): PR [322](https://github.com/bright-fakl/carto-flow/pull/322) ([report](https://bright-fakl.github.io/carto-flow-dev/symbol-landmarks/)), merged. d (Voronoi states with Voronoi counties): PR [325](https://github.com/bright-fakl/carto-flow/pull/325) ([report](https://bright-fakl.github.io/carto-flow-dev/nested-cartogram-voronoi/)), merged. e (remaining top-down pairs): PR [331](https://github.com/bright-fakl/carto-flow/pull/331) ([report](https://bright-fakl.github.io/carto-flow-dev/nested-cartogram-pairs/)), closed, superseded by PR 333. f and g on hold: the pipeline API is under review, with a grouped-cartogram wrapper and a `subdivide` function as the [proposal](https://bright-fakl.github.io/carto-flow-dev/grouped-cartogram-proposal/), with the implementation in PR [333](https://github.com/bright-fakl/carto-flow/pull/333) ([report](https://bright-fakl.github.io/carto-flow-dev/grouped-cartogram-test/)), merged: replaces `create_nested_cartogram`, with docs and changelog. A how-to on dissolving a member-level flow cartogram to groups is PR [332](https://github.com/bright-fakl/carto-flow/pull/332) ([report](https://bright-fakl.github.io/carto-flow-dev/size-groups-by-members/)), merged. `landmarks` becomes a dict of named GeoDataFrames (underscore names are not kept in flow history; breaking for flow, decided 2026-12-18): PR [334](https://github.com/bright-fakl/carto-flow/pull/334) ([report](https://bright-fakl.github.io/carto-flow-dev/named-landmarks/)), merged |
| split: parts arranged by position, radial slices | PR [337](https://github.com/bright-fakl/carto-flow/pull/337) ([report](https://bright-fakl.github.io/carto-flow-dev/ordered-radial-split/)) merged; done before PR 333; includes `radial_treemap` with `cuts` and `first_cut`. Gallery, tutorial and benchmark added; width search shared with `shrink` and sped up (radial treemap, 10 parts: 20 s to 7 s; shrink, 3 parts: 3.2 s to 0.8 s). Radial splits sped up (states by counties: radial treemap 190 s to 33 s), two crashes fixed. The shape rule no longer depends on vertex density. Radial areas from the edges and ring buffers near the piece: states by counties now 10 to 21 s. Thin-ring area error fixed; PR description rewritten. |
| shrink and radial slices: shortcuts for regular shapes | PR [340](https://github.com/bright-fakl/carto-flow/pull/340) ([report](https://bright-fakl.github.io/carto-flow-dev/scaled-core/)) merged. Includes the radial fast path for shapes whose outline faces the centroid (3 to 5 times faster). |
| split: straight cuts computed instead of searched | PR [341](https://github.com/bright-fakl/carto-flow/pull/341) ([report](https://bright-fakl.github.io/carto-flow-dev/exact-cuts/)) merged. Exact areas, about twice as fast on states; the order of two equal halves is now fixed; small shares exact; `tol` removed from `split`. |
| split: cuts at any angle | PR [342](https://github.com/bright-fakl/carto-flow/pull/342) ([report](https://bright-fakl.github.io/carto-flow-dev/cut-angles/)) merged. `direction` takes a number in degrees. |
| docstring examples run | PR [343](https://github.com/bright-fakl/carto-flow/pull/343) ([report](https://bright-fakl.github.io/carto-flow-dev/runnable-docstrings/)) merged. CI job `docstring-examples` runs them. |
| area of an empty geometry | PR [344](https://github.com/bright-fakl/carto-flow/pull/344) ([report](https://bright-fakl.github.io/carto-flow-dev/empty-ring-area/)) merged. |
| colors by position | PR [338](https://github.com/bright-fakl/carto-flow/pull/338) ([report](https://bright-fakl.github.io/carto-flow-dev/position-colors/)) merged 2026-12-18. Found: the symbol cartogram result does not keep the input index. |
| symbol result index | PR [339](https://github.com/bright-fakl/carto-flow/pull/339) ([report](https://bright-fakl.github.io/carto-flow-dev/symbol-result-index/)) merged 2026-12-18, breaking for 2.x: the result keeps the input index. |
| Studies: [#163](https://github.com/bright-fakl/carto-flow/issues/163) and [#164](https://github.com/bright-fakl/carto-flow/issues/164) rectangles; [#92](https://github.com/bright-fakl/carto-flow/issues/92) web tool; [#311](https://github.com/bright-fakl/carto-flow/issues/311) tiles on the sphere | nothing |
| Release 3.0.0 (does not wait for a public web tool, decided 2026-12-24) | everything above |

### H. Component scaling in the flow cartogram (3.0.0)

Design: landmass scaling, one least-squares fit of the landmass motions, blend on the grid. Plan in [plan.md](https://github.com/bright-fakl/carto-flow-dev/blob/main/flow-combined-prescale-study/plan.md), evidence in the [study](https://bright-fakl.github.io/carto-flow-dev/flow-combined-prescale-study/).

| plan pull requests | content | state | needs |
|---|---|---|---|
| 1 to 4, 6, 7 | component module, `component_scaling` option, polygon components (not yet used), polygon groups in pre-scaling, overlap warning, split of the loop | merged: [277](https://github.com/bright-fakl/carto-flow/pull/277) to [279](https://github.com/bright-fakl/carto-flow/pull/279), [281](https://github.com/bright-fakl/carto-flow/pull/281) to [283](https://github.com/bright-fakl/carto-flow/pull/283) | nothing |
| 5 | `"prescale"` uses polygon components | dropped 2026-12-13: results got worse | nothing |
| 8 | flat scaling field, fit and solver input, not yet used | merged: [286](https://github.com/bright-fakl/carto-flow/pull/286) ([report](https://bright-fakl.github.io/carto-flow-dev/component-flow-module-pr/)) | nothing |
| 9 | enable `"flow"` on flat maps | merged: [287](https://github.com/bright-fakl/carto-flow/pull/287) ([report](https://bright-fakl.github.io/carto-flow-dev/component-flow-enable-pr/)) | nothing |
| 10 to 12 | components on the result, ladders of grids, velocity and density modifiers | merged: [289](https://github.com/bright-fakl/carto-flow/pull/289) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-components-result-pr/)), [290](https://github.com/bright-fakl/carto-flow/pull/290) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-ladders-pr/)), [291](https://github.com/bright-fakl/carto-flow/pull/291) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-modifiers-pr/)) | nothing |
| fix | a later `"flow"` run uses the landmasses of the input | merged: [292](https://github.com/bright-fakl/carto-flow/pull/292) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-workflow-components-pr/)) | nothing |
| fix | with `repair-quadtree`, landmarks and displacement coordinates move with the mesh | merged: [293](https://github.com/bright-fakl/carto-flow/pull/293) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-quadtree-points-pr/)) | nothing |
| blend | a coast across narrow water moves with its own landmass ([cause](https://bright-fakl.github.io/carto-flow-dev/flow-bering-thread/)) | merged: [294](https://github.com/bright-fakl/carto-flow/pull/294) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-blend-drag-pr/)) | nothing |
| 13 | sphere scaling helpers, restructured | merged: [295](https://github.com/bright-fakl/carto-flow/pull/295) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-sphere-helpers-pr/)) | nothing |
| 14 | sphere scaling field and fit, not yet used | merged: [296](https://github.com/bright-fakl/carto-flow/pull/296) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-sphere-field-pr/)) | nothing |
| 15 | `"flow"` on the sphere | merged: [297](https://github.com/bright-fakl/carto-flow/pull/297) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-sphere-flow-pr/)) | nothing |
| 16 | speed of the component field | merged: [298](https://github.com/bright-fakl/carto-flow/pull/298) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-speed-pr/)) | nothing |
| 16b | compiled distance transform and fit sums | merged: [299](https://github.com/bright-fakl/carto-flow/pull/299) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-kernels-pr/)) | nothing |
| 17 | documentation | merged: [300](https://github.com/bright-fakl/carto-flow/pull/300) ([report](https://bright-fakl.github.io/carto-flow-dev/flow-scaling-docs-pr/)) | nothing |

### F. After 3.0.0

[#113](https://github.com/bright-fakl/carto-flow/issues/113) remaining benchmarks; [#313](https://github.com/bright-fakl/carto-flow/issues/313) extended comparison; [#90](https://github.com/bright-fakl/carto-flow/issues/90) anisotropy. [#79](https://github.com/bright-fakl/carto-flow/issues/79) rubber sheet: closed as not planned 2026-12-22.

## 4. Open issues, one line each

| issue | state |
|---|---|
| [#89](https://github.com/bright-fakl/carto-flow/issues/89) sphere cartograms | closed 2026-12-15; tile layouts split into [#311](https://github.com/bright-fakl/carto-flow/issues/311) |
| [#262](https://github.com/bright-fakl/carto-flow/issues/262) Voronoi on the sphere, run time | closed 2026-12-15 (307, 3 to 7 times faster) |
| [#304](https://github.com/bright-fakl/carto-flow/issues/304) Voronoi on the sphere, exact area solve and latitudes | closed 2026-12-15 as a known limitation; 306, 308 and [309](https://github.com/bright-fakl/carto-flow/pull/309) (stall option) merged |
| [#272](https://github.com/bright-fakl/carto-flow/issues/272) planar pre-scaling: growing groups overlap neighbors | closed 2026-12-15: the warning and `"flow"` scaling cover it |
| [#273](https://github.com/bright-fakl/carto-flow/issues/273) `Cartogram.save` does not store landmarks | closed 2026-12-15 (315) |
| [#274](https://github.com/bright-fakl/carto-flow/issues/274) sphere flow: linear animation across a pole raises | closed 2026-12-15 (314, the exception suggests `"nearest"`) |
| [#159](https://github.com/bright-fakl/carto-flow/issues/159) isotile | closed 2026-12-15 |
| [#235](https://github.com/bright-fakl/carto-flow/issues/235) compaction run time | closed 2026-12-22 as accepted: default runs faster, strength 1 slower (at most 12.8 s) |
| [#234](https://github.com/bright-fakl/carto-flow/issues/234) compaction cuts not nested in `release` | closed 2026-12-15 as a known limitation |
| [#113](https://github.com/bright-fakl/carto-flow/issues/113) benchmarks | 3.0.0: add peak memory, run the workflow successfully; slowdown limits in CI and detailed breakdowns dropped (decided 2026-12-26)  done: PR [503](https://github.com/bright-fakl/carto-flow/pull/503) merged, issue closed |
| [#312](https://github.com/bright-fakl/carto-flow/issues/312) flow comparison for 3.0.0; [#313](https://github.com/bright-fakl/carto-flow/issues/313) extended comparison | 312 is part of the release, 313 later; they replace #75 and #80 (closed 2026-12-15)  312: no shape measure, figures instead; no fast flow solver without a ready-made implementation (2026-12-26) |
| [#220](https://github.com/bright-fakl/carto-flow/issues/220) save/load for Voronoi and noncontiguous results | closed 2026-12-15 (316) |
| [#209](https://github.com/bright-fakl/carto-flow/issues/209) nested group cartogram | closed 2026-12-21; grouped wrapper (`subdivide`) merged |
| [#163](https://github.com/bright-fakl/carto-flow/issues/163) / [#164](https://github.com/bright-fakl/carto-flow/issues/164) rectangles in the centroid and packing layouts | [study](https://bright-fakl.github.io/carto-flow-dev/rectangle-symbols-study/) done 2026-12-20: one shared pair geometry, three PRs proposed; all five decisions made 2026-12-20 (see the page); #163 and #164 closed 2026-12-21 (PRs 378, 383); ellipses in [#381](https://github.com/bright-fakl/carto-flow/issues/381) |
| [#311](https://github.com/bright-fakl/carto-flow/issues/311) sphere mode for the tile layouts | [study](https://bright-fakl.github.io/carto-flow-dev/sphere-tile-layouts-study/) done 2026-12-20: icosahedral hexagon grid recommended; all seven decisions made 2026-12-20 (see the page); PRs 0 and 1 (issue 357, solver on a lattice description) can start Found on the way: [#357](https://github.com/bright-fakl/carto-flow/issues/357) |
| [PR 370](https://github.com/bright-fakl/carto-flow/pull/370) tiles on the sphere, one tile per region (issue 311, PR 2), stacked on PR 369 | merged 2026-12-21; [report](https://bright-fakl.github.io/carto-flow-dev/sphere-tiles/); decisions: tile cap 6000 |
| [#323](https://github.com/bright-fakl/carto-flow/issues/323) point input for symbol cartograms on the sphere | PR [348](https://github.com/bright-fakl/carto-flow/pull/348) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-point-input/)) merged 2026-12-21 (whole-earth sizing and the overlap warning kept); follow-up on the north drift of packing for sparse points: [#372](https://github.com/bright-fakl/carto-flow/issues/372) |
| [#324](https://github.com/bright-fakl/carto-flow/issues/324) landmarks in symbol, Voronoi and non-contiguous cartograms on the sphere | PR [350](https://github.com/bright-fakl/carto-flow/pull/350) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-landmarks-symbol-voronoi/)) merged for symbol and Voronoi; PR [351](https://github.com/bright-fakl/carto-flow/pull/351) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-landmarks-noncontiguous/)) merged for non-contiguous; issue closed |
| [#345](https://github.com/bright-fakl/carto-flow/issues/345) Voronoi cartogram of the world's continents raises `AttributeError` | PR [347](https://github.com/bright-fakl/carto-flow/pull/347) ([report](https://bright-fakl.github.io/carto-flow-dev/continent-thin-hole/)) merged: projects without rounding (exact join at longitude 180), replacing the earlier repair |
| [#346](https://github.com/bright-fakl/carto-flow/issues/346) non-contiguous cartogram can return a shape with a zero-area ring | fixed by PR 347 and by PR [352](https://github.com/bright-fakl/carto-flow/pull/352) ([report](https://bright-fakl.github.io/carto-flow-dev/world-data-snap/)) on the data side, both merged; PR 349 closed |
| [#362](https://github.com/bright-fakl/carto-flow/issues/362) point input without Voronoi cell areas and centroids; layouts declare `point_shapes` | plane part merged as PR 363 (2026-12-21); sphere part in PR 348 |
| [#372](https://github.com/bright-fakl/carto-flow/issues/372) packing layout on the sphere drifts symbols north (found with PR 348) | closed 2026-12-21: no filter on neighbor edges (no rule works cleanly); documentation of the outline and a warning in [#380](https://github.com/bright-fakl/carto-flow/issues/380); [report](https://bright-fakl.github.io/carto-flow-dev/packing-sphere-drift/); tests-only PR 374 closed unmerged |
| [PR 371](https://github.com/bright-fakl/carto-flow/pull/371) test: alignment of two quadtree morphs without the flaky vertex-count assertion | open |
| [PR 363](https://github.com/bright-fakl/carto-flow/pull/363) point input without Voronoi cell areas (issue 362), plane only | open; [report](https://bright-fakl.github.io/carto-flow-dev/point-shapes/); 3.10 typing fix pushed, CI rerunning; 3 decisions open |
| [#364](https://github.com/bright-fakl/carto-flow/issues/364) shared pair geometry for centroid and packing (prerequisite for rectangles) | [PR 367](https://github.com/bright-fakl/carto-flow/pull/367) merged 2026-12-21 (one intended change: centroid squares with coincident centers); [report](https://bright-fakl.github.io/carto-flow-dev/pair-geometry/) |
| [#366](https://github.com/bright-fakl/carto-flow/issues/366) tile solver on a lattice description (prerequisite for tiles on the sphere) | [PR 369](https://github.com/bright-fakl/carto-flow/pull/369) merged 2026-12-21, bit-identical planar results (33 cases); [report](https://bright-fakl.github.io/carto-flow-dev/tile-lattice/) |
| [#365](https://github.com/bright-fakl/carto-flow/issues/365) rectangles on the sphere: oriented boxes | closed: PR 405 merged 2026-12-23 |
| [#361](https://github.com/bright-fakl/carto-flow/issues/361) flow cartogram does not shrink a region of tiny weight to its target | closed: PR 409 merged 2026-12-23 |
| [#357](https://github.com/bright-fakl/carto-flow/issues/357) a vertex on a pole converts to the wrong longitudes | [PR 368](https://github.com/bright-fakl/carto-flow/pull/368) merged 2026-12-21; [report](https://bright-fakl.github.io/carto-flow-dev/pole-ring/) |
| [#358](https://github.com/bright-fakl/carto-flow/issues/358) packing layout: `topology_gate_distance` never closes the gate | closed 2026-12-22: gate and option removed ([PR 393](https://github.com/bright-fakl/carto-flow/pull/393), [report](https://bright-fakl.github.io/carto-flow-dev/packing-remove-gate/)) |
| [#359](https://github.com/bright-fakl/carto-flow/issues/359) flow and Voronoi on the sphere fail for a region collapsed to a point | closed: PR 402 merged 2026-12-23 |
| [#360](https://github.com/bright-fakl/carto-flow/issues/360) flat weighted Voronoi of world countries misses the target areas, cells collapse | [PR 375](https://github.com/bright-fakl/carto-flow/pull/375) merged 2026-12-21: the offset solve was a defect of the solver (concave dual maximization); [report](https://bright-fakl.github.io/carto-flow-dev/voronoi-flat-targets/) |
| [#355](https://github.com/bright-fakl/carto-flow/issues/355) Voronoi cartogram on the sphere misses the target areas of the world's continents | closed 2026-12-21 (not planned); limit of the method (land only one generator reaches), see [PR 373](https://github.com/bright-fakl/carto-flow/pull/373) (warning only) and [report](https://bright-fakl.github.io/carto-flow-dev/voronoi-sphere-targets/); `premorph=True` reaches the areas |
| [#376](https://github.com/bright-fakl/carto-flow/issues/376) Voronoi on the sphere: tiny regions keep cells that are too large, with premorph (21 of 177 cells off by more than 10 %) | fixed by PR 382 (issue stays open until the release notes are final) | [PR 382](https://github.com/bright-fakl/carto-flow/pull/382) merged 2026-12-22: dual ascent on the sphere plus one-cell fits; [report](https://bright-fakl.github.io/carto-flow-dev/voronoi-sphere-tiny-regions/) |
| [#385](https://github.com/bright-fakl/carto-flow/issues/385) numba spherical polygon area kernel for the sphere Voronoi solve | [study](https://bright-fakl.github.io/carto-flow-dev/sphere-area-kernel-study/) done 2026-12-21: 177 countries 35 s to about 22 s, no second user found; follow-up with speed-up ladder: 1.0-1.9x on inputs of 1.5-30 s with premorph, 3-8x without premorph on 50-177 countries; done: PRs 387 and 388 merged, issue closed 2026-12-22 |
| [#380](https://github.com/bright-fakl/carto-flow/issues/380) point input: document the outline for sparse points, warn about long neighbor edges (calibration needed) | closed 2026-12-22: documented ([PR 394](https://github.com/bright-fakl/carto-flow/pull/394), [report](https://bright-fakl.github.io/carto-flow-dev/point-input-outline/)); warning not planned |
| [#381](https://github.com/bright-fakl/carto-flow/issues/381) symbol layouts: ellipses with a uniform aspect ratio (own PR after rectangles PR 378) | open |
| [PR 377](https://github.com/bright-fakl/carto-flow/pull/377) fix: main failed after #348 and #370 together (tile layout on the sphere raised for point input); [report](https://bright-fakl.github.io/carto-flow-dev/tiles-sphere-point-input/) | merged 2026-12-21 |
| [PR 378](https://github.com/bright-fakl/carto-flow/pull/378) rectangles with one aspect ratio in the centroid and packing layouts (issue 163 part; `push_rule`; ellipses and per-region ratios left for PR 3); [report](https://bright-fakl.github.io/carto-flow-dev/rectangle-symbols-pr2/) | merged 2026-12-21 |
| [PR 379](https://github.com/bright-fakl/carto-flow/pull/379) tile layout on the sphere: tile_count, group_by, compactness, far pieces (issue 311 PR 3; PR 4 components/coast term/orientation and PR 5 tilegram document remain); [report](https://bright-fakl.github.io/carto-flow-dev/sphere-tiles-multi/) | merged 2026-12-21 |
| [PR 386](https://github.com/bright-fakl/carto-flow/pull/386) `pre_morph` for the tile layout on the sphere (issue 311), follows PR 384 (same docstring and CHANGELOG lines: second to merge rebases); [report](https://bright-fakl.github.io/carto-flow-dev/sphere-tiles-premorph/) | draft, review pending |
| [PR 384](https://github.com/bright-fakl/carto-flow/pull/384) tile layout on the sphere: components connected and spaced, coast term, orientation (issue 311 PR 4; PR 5 tilegram document remains, then `sphere_on_auto`; `pre_morph` on the sphere optional); [report](https://bright-fakl.github.io/carto-flow-dev/sphere-tiles-components/) | draft, review pending; coast term kept on the sphere, straight push stays off; `pre_morph` on the sphere is a separate PR (agent running) |
| [PR 383](https://github.com/bright-fakl/carto-flow/pull/383) rectangles with per-region aspect: column, array, "geometry", "bbox", "moments" (issue 164); [report](https://bright-fakl.github.io/carto-flow-dev/rectangle-aspects/); `preset_demers` unchanged (squares by definition) | merged 2026-12-21 |
| `premorph=` for the Voronoi cartogram on the sphere | PR [356](https://github.com/bright-fakl/carto-flow/pull/356) ([report](https://bright-fakl.github.io/carto-flow-dev/sphere-voronoi-premorph/)) open; `SphereBackend.generator_anchor` accepted; `component_scaling="flow"` in the morph removes most large errors, not those from Antarctica |
| geometry collections as input | PR [353](https://github.com/bright-fakl/carto-flow/pull/353) ([report](https://bright-fakl.github.io/carto-flow-dev/geometry-collections/)) merged |
| notify workflows fail at startup since GitHub blocks `pull_request_target` | PRs carto-flow [354](https://github.com/bright-fakl/carto-flow/pull/354) ([report](https://bright-fakl.github.io/carto-flow-dev/notify-trigger/)) and isotile [15](https://github.com/bright-fakl/isotile/pull/15) ([report](https://bright-fakl.github.io/carto-flow-dev/notify-trigger-isotile/)) merged; queued Update runs in carto-flow-dev check out the latest main |
| [#326](https://github.com/bright-fakl/carto-flow/issues/326) weighted Voronoi cartogram misses its areas when weights differ by orders of magnitude | found with the Texas counties; PR [329](https://github.com/bright-fakl/carto-flow/pull/329) ([report](https://bright-fakl.github.io/carto-flow-dev/voronoi-weight-failure/)) fixes Texas-type cases, merged; world countries by population still not solved (weights span 8 orders of magnitude) |
| [#327](https://github.com/bright-fakl/carto-flow/issues/327) optimize compaction for a few thousand regions | found with compaction of a nested cartogram of all US counties |
| [#419](https://github.com/bright-fakl/carto-flow/issues/419) map model: keep the outline state in results, animation and save | 3.0.0 |
| [#420](https://github.com/bright-fakl/carto-flow/issues/420) map model: one state for plane and sphere, grid filled from borders | closed 2026-12-24 |
| [#421](https://github.com/bright-fakl/carto-flow/issues/421) map model: shortest-path edges on the sphere | closed 2026-12-24 |
| [#422](https://github.com/bright-fakl/carto-flow/issues/422) map model: repair-crossings on the sphere | closed 2026-12-24 |
| [#423](https://github.com/bright-fakl/carto-flow/issues/423) map model: Voronoi, symbols and tiles accept the state | closed 2026-12-24; remainder in step 8 |
| [#424](https://github.com/bright-fakl/carto-flow/issues/424) map model: compaction on the shared borders | closed 2026-12-24; remainder in step 8 |
| [#425](https://github.com/bright-fakl/carto-flow/issues/425) gridless flow as a limited-feature algorithm | not assigned to a release |
| [#432](https://github.com/bright-fakl/carto-flow/issues/432) bug: sphere keyframe animation pairs different vertices silently | 3.0.0, fixed by PR 437 |
| [#433](https://github.com/bright-fakl/carto-flow/issues/433) bug: size_max_value gives no common size scale | fixed by PR 447 |
| [#434](https://github.com/bright-fakl/carto-flow/issues/434) bug: animations ignore the style's outline color and width | fixed by PR 448 |
| [#438](https://github.com/bright-fakl/carto-flow/issues/438) bug: Voronoi elastic boundary spikes and GEOSException | 3.0.0; done, PR [479](https://github.com/bright-fakl/carto-flow/pull/479) merged |
| [#439](https://github.com/bright-fakl/carto-flow/issues/439) option to read long edges as straight lines in longitude and latitude | not in 3.0.0 (decided 2026-12-25): the design needs more thought; 3.0.0 documents `densify_coverage`, PR [487](https://github.com/bright-fakl/carto-flow/pull/487) merged |
| [#443](https://github.com/bright-fakl/carto-flow/issues/443) bug: a tiny part can stop the compaction of the whole map | fixed by PR 452 |
| [#444](https://github.com/bright-fakl/carto-flow/issues/444) bug: projected input read on the sphere, wrong edges across 180 | fixed by PR 445 |
| [#449](https://github.com/bright-fakl/carto-flow/issues/449) bug: the Voronoi animation cuts off the edges of the map | fixed by PR 448 |
| [#453](https://github.com/bright-fakl/carto-flow/issues/453) bug: compaction returns Tennessee as an empty geometry | fixed by PR 454 |
| [#460](https://github.com/bright-fakl/carto-flow/issues/460) bug: a border a meter long can stall the compaction with no warning | 3.0.0; PR [491](https://github.com/bright-fakl/carto-flow/pull/491) merged; done |
| [#472](https://github.com/bright-fakl/carto-flow/issues/472) remove overlaps larger than the joining tolerance | closed 2026-12-26 as not planned |
| [#469](https://github.com/bright-fakl/carto-flow/issues/469) bug: Voronoi on the sphere raises GEOSException for the cells of another Voronoi cartogram | 3.0.0; done, PR [477](https://github.com/bright-fakl/carto-flow/pull/477) merged |
| [#474](https://github.com/bright-fakl/carto-flow/issues/474) bug: Voronoi on the sphere, two equal tiny regions on an island miss their areas | 3.0.0; done, PR [476](https://github.com/bright-fakl/carto-flow/pull/476) merged |
| [#481](https://github.com/bright-fakl/carto-flow/issues/481) bug: `TileLayout` runs out of memory for tiny regions spread over the earth | 3.0.0; done, PR [488](https://github.com/bright-fakl/carto-flow/pull/488) merged |
| [#482](https://github.com/bright-fakl/carto-flow/issues/482) bug: `plot_displacement` raises for a sphere tilegram without reference outlines | 3.0.0; done, PR [488](https://github.com/bright-fakl/carto-flow/pull/488) merged |
| [#484](https://github.com/bright-fakl/carto-flow/issues/484) bug: Voronoi on the sphere reads long edges as straight lines | 3.0.0 (decided 2026-12-25)  done: PR [500](https://github.com/bright-fakl/carto-flow/pull/500) merged |
| [#502](https://github.com/bright-fakl/carto-flow/issues/502) bug: Voronoi results depend on where the input vertices are | done: closed after PR [517](https://github.com/bright-fakl/carto-flow/pull/517) |
| [#505](https://github.com/bright-fakl/carto-flow/issues/505) bug: sphere flow rejects a projected world input with Antarctica | 3.0.0 (decided 2026-12-27); done: PR [508](https://github.com/bright-fakl/carto-flow/pull/508) merged |
| [#507](https://github.com/bright-fakl/carto-flow/issues/507) bug: sphere Voronoi amplifies very small input differences | 3.0.0; PR [517](https://github.com/bright-fakl/carto-flow/pull/517) merged |
| [#509](https://github.com/bright-fakl/carto-flow/issues/509) reprojection that does not tear polygons, for results and users | done: PR [519](https://github.com/bright-fakl/carto-flow/pull/519) merged |
| [#510](https://github.com/bright-fakl/carto-flow/issues/510) bug: world compaction from a conic projection runs out of memory | done: PR [512](https://github.com/bright-fakl/carto-flow/pull/512) merged; memory study done (report compaction-memory-fine-detail) |
| [#538](https://github.com/bright-fakl/carto-flow/issues/538) enhancement: one Voronoi relaxation loop for flat maps and the sphere | tentatively 3.0.0 (sphere repair check in; the rest depends on a prototype's run time); filed 2026-12-29, not started |
| [#539](https://github.com/bright-fakl/carto-flow/issues/539) enhancement: compaction option to merge parts of the same region | 3.0.0; done: merged in [PR 545](https://github.com/bright-fakl/carto-flow/pull/545) on 2026-12-31 |
| [#540](https://github.com/bright-fakl/carto-flow/issues/540) enhancement: design study for following compaction vertices from input to result | 3.0.0 if the study shows it is possible; after #539; filed 2026-12-29, not started |
| [#546](https://github.com/bright-fakl/carto-flow/issues/546) enhancement: compaction option to let small islands shrink away, size limit relative or absolute | 3.0.0; done: merged in [PR 545](https://github.com/bright-fakl/carto-flow/pull/545) on 2026-12-31 |
| [#547](https://github.com/bright-fakl/carto-flow/issues/547) bug: compaction zero target values can crash, not return or miss areas | 3.0.0; filed 2026-12-30; rewritten 2026-12-31 as follow-up of PR 545; [PR 548](https://github.com/bright-fakl/carto-flow/pull/548) merged 2027-01-01 (779fac1), partial; far-from-input targets still open; pinning replacement studied 2027-01-01, not ready; edge-crossing fix prototyped; [PR 549](https://github.com/bright-fakl/carto-flow/pull/549) (gradual area change) closed 2027-01-02, no gain in the intended uses; [PR 550](https://github.com/bright-fakl/carto-flow/pull/550) (coast_pull, targets from flow results) merged (11ddd7f) |
| [#544](https://github.com/bright-fakl/carto-flow/issues/544) enhancement: study further compaction run time optimization | 3.0.0; filed 2026-12-29, not started |
| [#521](https://github.com/bright-fakl/carto-flow/issues/521) bug: flat-map Voronoi results change a lot with tiny input differences | done: PR [524](https://github.com/bright-fakl/carto-flow/pull/524) merged 2026-12-28; large maps stay slow (issue 526) |
| [#529](https://github.com/bright-fakl/carto-flow/issues/529) Voronoi cartogram: keep cells connected over land | after 3.0.0 (decided 2026-12-28); replaces land distance, which 3.0.0 removes |
| flow default `grid="auto"` | decided 2026-12-27: keep 256. Queued for the next free agent: stall warning names grid="auto" for flat maps; check the tile pre-morph |
| [#513](https://github.com/bright-fakl/carto-flow/issues/513) bug: sphere results in a conic projection are distorted near the far pole | done: PR [516](https://github.com/bright-fakl/carto-flow/pull/516) merged |
| [#514](https://github.com/bright-fakl/carto-flow/issues/514) bug: polar stereographic world input fails with an unclear error | done: PR [518](https://github.com/bright-fakl/carto-flow/pull/518) merged |
| [#499](https://github.com/bright-fakl/carto-flow/issues/499) Voronoi cells do not follow thin shapes after premorph | done: documented as a limitation, PR [522](https://github.com/bright-fakl/carto-flow/pull/522) merged |
| [#485](https://github.com/bright-fakl/carto-flow/issues/485) square tiles for tile layouts on the sphere | 3.0.0 (decided 2026-12-26); [study](https://bright-fakl.github.io/carto-flow-dev/square-sphere-tiles-study/) done  done: PR [504](https://github.com/bright-fakl/carto-flow/pull/504) merged |
| [#486](https://github.com/bright-fakl/carto-flow/issues/486) bug: a table valid in longitude and latitude is rejected as self-intersecting on the sphere | done, PR [483](https://github.com/bright-fakl/carto-flow/pull/483) merged |
| [#489](https://github.com/bright-fakl/carto-flow/issues/489) bug: `to_tilegram` writes wrong tile references for a trimmed flat tile layout | 3.0.0; PR [490](https://github.com/bright-fakl/carto-flow/pull/490) merged; done |
| [#495](https://github.com/bright-fakl/carto-flow/issues/495) restyle size and gap of a loaded tilegram with the creation settings | 3.0.0; done, PR [496](https://github.com/bright-fakl/carto-flow/pull/496) merged |
| [#498](https://github.com/bright-fakl/carto-flow/issues/498) world flow cartogram on the sphere exports an invalid Antarctica | 3.0.0; after PR 483  done: PR [501](https://github.com/bright-fakl/carto-flow/pull/501) merged |
| [#475](https://github.com/bright-fakl/carto-flow/issues/475) bug: compaction, connected borders can cross and leave regions overlapping | 3.0.0 (decided 2026-12-25); PR 471 merged, PR [480](https://github.com/bright-fakl/carto-flow/pull/480) merged; done |
| [#431](https://github.com/bright-fakl/carto-flow/issues/431) animations draw landmarks and displacement coordinates | fixed by PR 448 |
| [#430](https://github.com/bright-fakl/carto-flow/issues/430) insets for far-away regions | not assigned to 3.0.0 |
| [#426](https://github.com/bright-fakl/carto-flow/issues/426) bug: tiny sphere output part read as the whole globe | 3.0.0, fixed by PR 428 (map model step 1, merged 2026-12-24) |
| [#417](https://github.com/bright-fakl/carto-flow/issues/417) study: one pole-free representation of region outlines on the sphere | closed as completed (2026-12-24); followed by the map model |
| [#418](https://github.com/bright-fakl/carto-flow/issues/418) study: cubed-sphere or icosahedral grid for flow cartograms on the sphere | closed as not planned (2026-12-23); [study](https://bright-fakl.github.io/carto-flow-dev/sphere-grid-study/) |
| [#328](https://github.com/bright-fakl/carto-flow/issues/328) Voronoi cartogram: regions given as several rows (pieces) | after 3.0.0 (decided 2026-12-26; may become obsolete, see the thin-shape limitation); found with Michigan in the nested cartogram ([#209](https://github.com/bright-fakl/carto-flow/issues/209)); `group_by` stays for contiguity, flow not needed; PR [330](https://github.com/bright-fakl/carto-flow/pull/330) ([report](https://bright-fakl.github.io/carto-flow-dev/voronoi-region-pieces/)) adds `region_by`, on hold since 2026-12-19: separate landmass rows with `premorph` on did not work well for Michigan; replacing `_paired_parts` in landmarks is still open |
| [#317](https://github.com/bright-fakl/carto-flow/issues/317) describe how to read a cartogram (`result.describe()`) | not scheduled; nested cartograms ([#209](https://github.com/bright-fakl/carto-flow/issues/209)) would build on it |
| [#163](https://github.com/bright-fakl/carto-flow/issues/163), [#164](https://github.com/bright-fakl/carto-flow/issues/164) rectangles | study of the effort first |
| [#92](https://github.com/bright-fakl/carto-flow/issues/92) web app | design and feasibility study first; 3.0.0 does not wait for a public web tool (decided 2026-12-24) |
| [#135](https://github.com/bright-fakl/carto-flow/issues/135) water landmarks with pre-scaling | closed 2026-12-15 (314, a warning) |
| [#311](https://github.com/bright-fakl/carto-flow/issues/311) sphere mode for the tile layouts | closed 2026-12-25; square tiles split into [#485](https://github.com/bright-fakl/carto-flow/issues/485) |
| [#90](https://github.com/bright-fakl/carto-flow/issues/90), [#79](https://github.com/bright-fakl/carto-flow/issues/79) | low priority, after 3.0.0 |

The isotile repository has no open PR or issue; isotile 0.1.0 is released.

Open point in component scaling, left for now (2026-12-14): with `"flow"`, the motion fades within a few cells off the coasts, which can distort offshore landmarks and displacement coordinates badly ([report](https://bright-fakl.github.io/carto-flow-dev/component-flow-enable-pr/)). A smoother fill of the water is the untried fix.

Open points in merged work: run time above about 1800 regions with `tiles`; a one-tile hole in US states (MO/KY); thin arms and county-scale run time of compaction; sphere compaction rejects landmarks, zero targets and point rows; a cut to a hole in the disk maps can pass on either side, which shifts landmarks next to it by up to about one triangle.

## 5. Not verified

- CI on `main` after the merges of [284](https://github.com/bright-fakl/carto-flow/pull/284) and [285](https://github.com/bright-fakl/carto-flow/pull/285) (running when this was written; some checks of the two pull requests had not finished at the merge).

## 6. Where things live

Dev reports: this repository. Memory and decisions of earlier sessions are not part of the repository; the dates of decisions are in the reports.

## 7. Reports

Open on purpose:

| report | status | next |
|---|---|---|
| master-plan | open | this page |
| sphere-3-0-decisions | open | until G13 to G17 are merged |
| flow-combined-prescale-study | open | until component scaling is merged |
| sphere-hex-grid-prototype | open | tiles on the sphere: not decided |
| flow-prescale-study, flow-designed-density-study | open | to check whether the combined study replaces them |
| exploration-overview | on-hold | waits for [#75](https://github.com/bright-fakl/carto-flow/issues/75) |

## 8. Clean-up

| item | state |
|---|---|
| Untracked directories in the carto-flow checkout: `.kilo/`, `_deferred/`, `data/`, `notebooks/`, `plans/` | yours to decide |
| 21 worktrees besides the main checkout | remove finished ones after your confirmation |
| About 100 remote and 98 local branches, most of merged PRs | not deleted |
| isotile GUI: staging Space `devfakl/isohedral-tiling-ui-staging`; issues #9 (dark mode), #6 (parameter range), #4 (edge curve presets) in `isohedral-tiling-ui` | issues open on 2026-12-11; staging Space to check |

## 9. Completed

### Merged PRs

| step | item | state | needs | links |
|---|---|---|---|---|
| A1 | PR 210 tiles layout | merged into `main` (2026-12-06, squash `a097202`) | nothing | [#210](https://github.com/bright-fakl/carto-flow/pull/210) |
| A2 | PR 215 seeded simulated annealing, graded direction | merged into `main` (2026-12-06, squash `a9449b5`) | nothing | [#215](https://github.com/bright-fakl/carto-flow/pull/215), [tile-single-assignment-pr](https://bright-fakl.github.io/carto-flow-dev/tile-single-assignment-pr/) |
| A3 | PR 216 supplied adjacency | merged into `main` (2026-12-06, squash `f749fa5`) | nothing | [#216](https://github.com/bright-fakl/carto-flow/pull/216), [tile-adjacency-pr](https://bright-fakl.github.io/carto-flow-dev/tile-adjacency-pr/) |
| A4 | PR 217 tile size and hole counts | merged into `main` (2026-12-06, squash `320d51b`) | nothing | [#217](https://github.com/bright-fakl/carto-flow/pull/217), [tile-size-pr](https://bright-fakl.github.io/carto-flow-dev/tile-size-pr/) |
| A4b | Options consistency review of the stack (decision 7): [#222](https://github.com/bright-fakl/carto-flow/pull/222) tile-level sizes (`size_normalization`, `tile_size_expansion="shared"`), symbols in input order and `group_index` with `tile_count`, `compactness` and `components` on one tile per region (per-path default: whole lattice on the single path so default results are unchanged, 0.75 with `tile_count` or `group_by`); decision 9: the tile size does not depend on `size_normalization`; `tile_scale` replaces `tile_size`, symbols follow the tile | merged into `main` (2026-12-07, squash `b4ef05a`) | nothing | decision 8 (neighbor test) and `distance_tolerance`/`adjacency_mode` stay out of it; [tile-options-pr](https://bright-fakl.github.io/carto-flow-dev/tile-options-pr/) |
| A4c | Explanation follow-up: more docstrings that say what is computed and how, and a review of the explanation pages so that non-experts can follow the algorithms; is a new PR on `main`, independent of A4b and may merge first (A4b then updates the docs for the behavior it changes); docstrings and the comments next to the code, not only the docstrings | merged into `main` (2026-12-06, squash `a83bce3`) | nothing | [#221](https://github.com/bright-fakl/carto-flow/pull/221), [tile-explanations-pr](https://bright-fakl.github.io/carto-flow-dev/tile-explanations-pr/), [symbol-cartogram-tile-layout](https://bright-fakl.github.io/carto-flow/explanations/symbol-cartogram-tile-layout/) |
| A5 | Merge A1 to A4 into `main` (squash, each retargeted to `main`, `main` merged into the next branch with the branch side kept; the base branches are not deleted) | done 2026-12-06; `main` equals the tip of `feat/tiles-size` | nothing | [#217](https://github.com/bright-fakl/carto-flow/pull/217) |
| PR 219 `to_geojson` on every cartogram result | merged into `main` (2026-12-07, squash `f3bbe32`) | nothing | [#219](https://github.com/bright-fakl/carto-flow/pull/219), [report](https://bright-fakl.github.io/carto-flow-dev/cartogram-to-geojson-pr/) |
| PR 213 `compact_coverage` (closes #212) | merged into `main` (2026-12-07, squash `5bc7802`; closes #212) | open points after merge: thin arms and county-scale run time; doubtful behaviors listed in the PR body (`allow_split` protects every border with open water at both ends, `coast_weight` effect depends on the coast share of vertices, peninsulas are never retracted) | [#213](https://github.com/bright-fakl/carto-flow/pull/213), [compaction](https://bright-fakl.github.io/carto-flow-dev/compaction/) |
| C1 | PR [#224](https://github.com/bright-fakl/carto-flow/pull/224) tiles parity: progress messages, clear errors for an all-zero and a NaN `tile_count`, tests | merged into `main` (2026-12-07, squash `8eedddc`) | nothing | [tiles-parity-pr](https://bright-fakl.github.io/carto-flow-dev/tiles-parity-pr/) |
| C8 | PR [#223](https://github.com/bright-fakl/carto-flow/pull/223) remove the `CirclePacking*` aliases and the `"topology"` key | merged into `main` (2026-12-07, squash `6631772`) | nothing | [remove-packing-aliases-pr](https://bright-fakl.github.io/carto-flow-dev/remove-packing-aliases-pr/) |
| C2 | PR [#225](https://github.com/bright-fakl/carto-flow/pull/225) tiles decoupled from mosaic code: `TileLayoutResult` on `TiledLayoutResult`, `allowed_tile_indices`, `show_allowed`, legacy load of saved grid and mosaic results | merged into `main` (2026-12-07, squash `5570283`) | nothing | [tiles-decouple-pr](https://bright-fakl.github.io/carto-flow-dev/tiles-decouple-pr/) |
| C3 | PR [#226](https://github.com/bright-fakl/carto-flow/pull/226) preset, README, docs and examples use `tiles` | merged into `main` (2026-12-07, squash `b211b76`) | nothing | [tiles-consumers-pr](https://bright-fakl.github.io/carto-flow-dev/tiles-consumers-pr/) |
| C3b | PR [#227](https://github.com/bright-fakl/carto-flow/pull/227) one neighbor test: `find_adjacent_pairs` removed, generic `find_bordering_pairs` (absolute buffer and min_length), `find_neighbor_pairs` for the pipeline and tiles | merged into `main` (2026-12-07, squash `713a4f8`) | nothing | [one-neighbor-test-pr](https://bright-fakl.github.io/carto-flow-dev/one-neighbor-test-pr/) |
| C5 | PR [#228](https://github.com/bright-fakl/carto-flow/pull/228) migration guide for 3.0, one Migration menu with the 3.0 and 2.0 guides | merged into `main` (2026-12-07, squash `442f951`) | nothing | [migration-3-0-pr](https://bright-fakl.github.io/carto-flow-dev/migration-3-0-pr/) |
| C4 | PR [#229](https://github.com/bright-fakl/carto-flow/pull/229) remove grid and mosaic; `core_tiles` renamed `allowed_tiles`; closes #198 and #208; tag `archive/grid-mosaic-last` on `713a4f8`; bugs filed as [#230](https://github.com/bright-fakl/carto-flow/issues/230) and [#231](https://github.com/bright-fakl/carto-flow/issues/231) | merged into `main` (2026-12-07, squash `858c92a`) | nothing | [remove-grid-mosaic-pr](https://bright-fakl.github.io/carto-flow-dev/remove-grid-mosaic-pr/) |
| C9 | D12 clean-up done 2026-12-07: tag `archive/mosaic-lattice-phase` on the head of the 204 branch (`96da6f7`), remote branch `fix-mosaic-calibration-offsets-192` deleted, untracked `src/carto_flow/mosaic_cartogram/` tarred to `~/mosaic_cartogram-untracked-2026-12-07.tar.gz` (16 entries, 73 KB) and removed from the checkout | done | nothing | |
| C7 | D4 measured and decided 2026-12-08: do not port the path pruning and satellite fix; #191 and #205 closed as not planned; tag `archive/repair-contiguity-search` kept; `repair_contiguity` stays exported from `geo_utils` (Voronoi uses it) | done | nothing | [repair-contiguity-measurements](https://bright-fakl.github.io/carto-flow-dev/repair-contiguity-measurements/) |
| #202 | PR [#239](https://github.com/bright-fakl/carto-flow/pull/239) flow step floor `dt*1e-5` | merged into `main` (2026-12-09, squash `6d710ab`; closes #202) | nothing | [flow-step-floor-pr](https://bright-fakl.github.io/carto-flow-dev/flow-step-floor-pr/) |
| D2 | PR [#238](https://github.com/bright-fakl/carto-flow/pull/238) `to_tilegram` and `apply_tilegram` on `SymbolCartogram`, with the JSON Schema | merged into `main` (2026-12-10, squash `6ad12c0`; closes #218) | nothing | [tilegram-document-pr](https://bright-fakl.github.io/carto-flow-dev/tilegram-document-pr/) |
| star import | PR [#249](https://github.com/bright-fakl/carto-flow/pull/249) star import of `symbol_cartogram` | merged into `main` (2026-12-10, squash `7ca3289`) | nothing | [star-import-pr](https://bright-fakl.github.io/carto-flow-dev/star-import-pr/) |

### Merged 2026-12-18

- PR [334](https://github.com/bright-fakl/carto-flow/pull/334) `landmarks` as a dict of named GeoDataFrames, `Cartogram.landmarks` ([report](https://bright-fakl.github.io/carto-flow-dev/named-landmarks/)), squash `20ce475`.
- PR [335](https://github.com/bright-fakl/carto-flow/pull/335) flow region areas with compiled code ([report](https://bright-fakl.github.io/carto-flow-dev/serial-area-kernel/)), squash `7b0a8bf`.
- PR [336](https://github.com/bright-fakl/carto-flow/pull/336) less work per flow iteration outside the FFT ([report](https://bright-fakl.github.io/carto-flow-dev/flow-field-steps/)), squash `04c9b17`.

### Merged 2026-12-11 to 2026-12-14

- Performance pages: [264](https://github.com/bright-fakl/carto-flow/pull/264), [275](https://github.com/bright-fakl/carto-flow/pull/275).
- Sphere and `projection=`: [265](https://github.com/bright-fakl/carto-flow/pull/265) to [271](https://github.com/bright-fakl/carto-flow/pull/271), [276](https://github.com/bright-fakl/carto-flow/pull/276), [284](https://github.com/bright-fakl/carto-flow/pull/284), [285](https://github.com/bright-fakl/carto-flow/pull/285).
- Component scaling: [277](https://github.com/bright-fakl/carto-flow/pull/277) to [279](https://github.com/bright-fakl/carto-flow/pull/279), [281](https://github.com/bright-fakl/carto-flow/pull/281) to [283](https://github.com/bright-fakl/carto-flow/pull/283), [286](https://github.com/bright-fakl/carto-flow/pull/286).
- Input checks of the flow morph: [288](https://github.com/bright-fakl/carto-flow/pull/288).
- Component scaling `"flow"` on flat maps: [287](https://github.com/bright-fakl/carto-flow/pull/287).

### Closed PRs of the grid layout

| PR | content | state |
|---|---|---|
| [#207](https://github.com/bright-fakl/carto-flow/pull/207) | grid assigns tiles by one energy | closed unmerged 2026-12-06; branch kept as tag `archive/grid-energy`; [report](https://bright-fakl.github.io/carto-flow-dev/grid-energy-assignment-pr/) |
| [#206](https://github.com/bright-fakl/carto-flow/pull/206) | grid closes a one-tile gap between groups (partial fix of #198) | closed unmerged 2026-12-06; branch kept as tag `archive/grid-island-fix`; [report](https://bright-fakl.github.io/carto-flow-dev/grid-island-fix-pr/) |

#206 and #207 were not ready (conflicts with `main`, #206 acceptance not met, #207 a draft with a failing check and a new default) and were not confirmed improvements; both reports record the numbers of 2026-11-01 to 11-03. The tag `archive/*` points at each branch head.

### Other completed items

- Review and merge of PRs 210, 215, 216, 217 (decision 4), 2026-12-06.
- `to_geojson` default and the check of `save`/`load` (decision 6), done in #219.
- Explanation pass for the tiles layout and compaction (A4c, PR 213 documentation), 2026-12-06.
- Reports closed 2026-12-06: see section 7 for the open ones.

### Merged 2026-12-10 and 2026-12-11

- Zero values and point polygons: [240](https://github.com/bright-fakl/carto-flow/pull/240), [243](https://github.com/bright-fakl/carto-flow/pull/243), [244](https://github.com/bright-fakl/carto-flow/pull/244) (with Voronoi landmarks, [251](https://github.com/bright-fakl/carto-flow/pull/251)).
- Tilegram: [247](https://github.com/bright-fakl/carto-flow/pull/247), [250](https://github.com/bright-fakl/carto-flow/pull/250), [259](https://github.com/bright-fakl/carto-flow/pull/259), [260](https://github.com/bright-fakl/carto-flow/pull/260).
- Sphere: [245](https://github.com/bright-fakl/carto-flow/pull/245), [246](https://github.com/bright-fakl/carto-flow/pull/246), [248](https://github.com/bright-fakl/carto-flow/pull/248), [252](https://github.com/bright-fakl/carto-flow/pull/252), [253](https://github.com/bright-fakl/carto-flow/pull/253), [254](https://github.com/bright-fakl/carto-flow/pull/254), [256](https://github.com/bright-fakl/carto-flow/pull/256), [257](https://github.com/bright-fakl/carto-flow/pull/257), [261](https://github.com/bright-fakl/carto-flow/pull/261).

## 10. Decisions made

| # | decision | where | recommendation |
|---|---|---|---|
| 1 | Removal of grid and mosaic: D1 to D13 of the removal page | [remove-grid-mosaic-proposal](https://bright-fakl.github.io/carto-flow-dev/remove-grid-mosaic-proposal/) | decided 2026-12-07, one at a time: D1 remove in 3.0.0 without a deprecation release, D2 symbols by region, then tile, D3 large inputs do not block the removal or the release (times documented, run time improved in the optional PR C6); D5 remove `SymbolShape` and `SymbolOrientation` (nothing reads them); D6 one `TileLayoutResult` on `TiledLayoutResult` (`GridLayoutResult` and `MosaicLayoutResult` deleted), `allowed_tile_indices` replaces `core_tile_indices` and `pool_tile_indices`, `show_allowed` (one edge color) replaces `show_pool` and its three style arguments, `LayoutData.components` and `component_labels` removed; D7 keep `tile_size_expansion="shared"` supported in tiles; D8 no warning, a minimal note on `TileLayout` (the arguments only compute adjacency, as for any layout); D9 `pre_morph` stays False, listed first in the mosaic migration; D10 `tile_map_cartogram` keeps name and signature, built on `TileLayout`; D11 remove the `CirclePacking*` aliases and the `"topology"` key in 3.0.0 (PR C8); D4 and D13 are settled by decisions 10 and 9; D4 is decision 10 and D13 is decision 9; D12 archive tag `archive/mosaic-lattice-phase` for the branch of PR 204, tar copy of the untracked `src/carto_flow/mosaic_cartogram/` in the home directory, then delete both (at C9, after your confirmation of the moment) |
| 2 | Tag for the last commit that holds grid and mosaic | [remove-grid-mosaic-proposal](https://bright-fakl.github.io/carto-flow-dev/remove-grid-mosaic-proposal/) | decided 2026-12-07: tag `archive/grid-mosaic-last` on the parent of the PR 4 squash commit, just before PR 4 merges (so PRs 1 to 3 and the tiles fixes are included); the speedup of #205 is kept apart as `archive/repair-contiguity-search` (decision 10), and the two tags together are the best state of grid and mosaic |
| 3 | Tilegram format | [tilegram-format-proposal](https://bright-fakl.github.io/carto-flow-dev/tilegram-format-proposal/) | decided 2026-12-07, one at a time: format `"tilegram"` and repository `tilegram-editor`; periodic and explicit lattices in 1.0; specification with a JSON Schema in carto-flow for 3.0.0, moved to `tilegram-editor` when it starts; `to_tilegram` and `apply_tilegram` as methods of `SymbolCartogram`; free tile counts rejected on apply; apply to a different lattice rejected in 3.0.0; only `tiles` exports |
| 4 | Review and merge PRs 210, 215, 216, 217 | done 2026-12-06 | none |
| 5 | Tile editing in 3.0.0 | issue #218 | decided 2026-12-07: export and apply (#218: `to_tilegram`, `apply_tilegram`) ship in 3.0.0; the `tilegram-editor` repository proceeds in parallel and does not block the release |
| 6 | `to_geojson` default and the check of `save`/`load` | done in #219 | none |
| 7 | Options interface of `tiles`: `compactness` and `components` apply only with `tile_count` and `group_by` (ignored with one tile per region); same for `adjacency` (single only), `shared`, `size_normalization`. Support them for one tile per region, with which defaults? | [tile-options-audit](https://bright-fakl.github.io/carto-flow-dev/tile-options-audit/) | support both through the allocation mask (prototype, small); decide the `compactness` default per path or lower and common after measuring grouped inputs |
| 8 | Neighbor test | [tile-options-audit](https://bright-fakl.github.io/carto-flow-dev/tile-options-audit/) | decided 2026-12-07 and merged (#227): one implementation; `find_adjacent_pairs` removed, `find_bordering_pairs` takes absolute `buffer` and `min_length`, all callers migrated, `compute_adjacency` and tiles share `find_neighbor_pairs` |
| 9 | Tile size and `size_normalization` in `tiles` (replaces the tile rule of D13): the tile size does not depend on `size_normalization` | [tile-options-pr](https://bright-fakl.github.io/carto-flow-dev/tile-options-pr/) | decided 2026-12-06: default tile = geometry area / n for `"max"` and `"total"`; symbols are drawn at the sizes of the pipeline relative to that tile (`"total"` can exceed the tile); `tile_scale` (area factor on the tile, default 1) replaces the `tile_size` option and scales tiles and symbols together; `TileMetrics.tile_size` stays a length; no warning for `"total"` |
| 10 | PR 205 (`repair_contiguity` speedup): merge before the removal so that grid and mosaic are in the best state, or keep it out of `main` | [repair-contiguity-search-pr](https://bright-fakl.github.io/carto-flow-dev/repair-contiguity-search-pr/) | decided 2026-12-07: keep it out of `main`; the head of the branch is the tag `archive/repair-contiguity-search`; the tag for the last commit with grid and mosaic (decision 2) is set separately |
| 11 | Release of the tilegram follow-ups | issues #241, #242 | decided 2026-12-09: `from_tilegram` (#241) and tile data in save/load (#242) both ship in 3.0.0 |
| 12 | Sphere cartograms (#89) in 3.0.0 | [sphere-cartograms-study](https://bright-fakl.github.io/carto-flow-dev/sphere-cartograms-study/) | decided 2026-12-10: phases 1, 2 and 3 are part of 3.0.0 |
| 13 | Globe views for all cartogram types | [globe-visualization-proposal](https://bright-fakl.github.io/carto-flow-dev/globe-visualization-proposal/) | decided 2026-12-10: d3-geo from a CDN for the HTML globe; whole-earth symbols after S1 to S3; S1 and S3 in 3.0.0, S2, S4, S5 after |
| 14 | Tilegram format 1.0 | [tilegram-format-1-0-decisions](https://bright-fakl.github.io/carto-flow-dev/tilegram-format-1-0-decisions/) | decided 2026-12-10, one at a time: format serves a full creator and editor; no constraints, edits, scale, color or window; groups with `contiguous`; GeoJSON rings; one follow-up PR on top of 250 |
| 15 | Sphere cartograms after review | [sphere-3-0-decisions](https://bright-fakl.github.io/carto-flow-dev/sphere-3-0-decisions/) | decided 2026-12-10, one at a time: `projection="auto"` on every type, results in the input CRS, pole study before 3.0.0; 243, 244 and 251 merged 2026-12-10 |
