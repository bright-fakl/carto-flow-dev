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

State on 2026-12-07. PRs 210, 213, 215, 216, 217, 219, 221 and 222 are merged into `main`. Nothing is merged without an explicit decision of the owner. This page is edited in place whenever an item changes (a PR opened, merged or closed, a decision made, a report closed); the date above is the last edit.
State on 2026-12-10. This page lists only what is still to be done. Completed work and decisions already made are at the end (sections 9 and 10). Nothing is merged without an explicit decision of the owner. The page is edited in place whenever an item changes (a PR opened, merged or closed, a decision made, a report closed); the date above is the last edit.

## How to read this page

- Sections 1 to 8 hold open items only, in the order they can be done. "Needs" says what blocks the item; "Owner" is who must act next (you or Claude). The labels C1 to C9, D2, D3 and E keep the names that other pages refer to.
- Release target: carto-flow 3.0.0. `tiles` replaces the grid and mosaic layouts in it.
- Section 7 lists reports that can be closed. Section 8 lists clean-up. Section 9 lists completed items, section 10 the decisions made.

## 1. Decisions waiting for you

- #89 globe views: 252, 253 and 254 merged 2026-12-11; open: [255](https://github.com/bright-fakl/carto-flow/pull/255) (symbols; not to be merged: decided 2026-12-11 to replace it with a sphere mode of packing and centroid, [sphere-packing-study](https://bright-fakl.github.io/carto-flow-dev/sphere-packing-study/)), [256](https://github.com/bright-fakl/carto-flow/pull/256) and [257](https://github.com/bright-fakl/carto-flow/pull/257): your review and merge.
- PR [261](https://github.com/bright-fakl/carto-flow/pull/261) `plot_globe` layer order (a later layer draws above the borders of an earlier one): your review and merge; [report](https://bright-fakl.github.io/carto-flow-dev/globe-layer-order-pr/).
- #89 sphere cartograms: review and merge PRs [245](https://github.com/bright-fakl/carto-flow/pull/245), [246](https://github.com/bright-fakl/carto-flow/pull/246) and [248](https://github.com/bright-fakl/carto-flow/pull/248), in that order (stacked). The figures of 248 are in its [report](https://bright-fakl.github.io/carto-flow-dev/sphere-flow-pr/).

All decisions of the removal page (D1 to D13), the tilegram format, the tile editing scope, the neighbor test and the tag are made; see section 10. The deletions of C9 need your go-ahead when the time comes.

## 2. Dependency graph

```
main (tiles layout, options, compaction and to_geojson are merged)
 |
 |      removal PR 1 (tiles parity) -> PR 2 (decouple, legacy load) -> PR 3 (consumers) -> PR 4 (remove)
 |                                                                                          -> PR 5 (migration guide)
 |      editor repository (#218 export/apply is merged)
 '- symbol benchmarks (after PR 4), comparison run, release
```

## 3. Work to do

### C. Removing grid and mosaic

| step | content | needs |
|---|---|---|
| C6 | Optional PR 6: run time on large inputs | nothing; not blocking unless you decide so (decision D3) |

### D. Tile editing

| step | content | needs |
|---|---|---|
| D4 | [#241](https://github.com/bright-fakl/carto-flow/issues/241): `SymbolCartogram.from_tilegram`, load a document from another producer (3.0.0) | PR [250](https://github.com/bright-fakl/carto-flow/pull/250) merged 2026-12-11, was stacked on 247 ([report](https://bright-fakl.github.io/carto-flow-dev/from-tilegram-pr/)) |
| D5 | [#242](https://github.com/bright-fakl/carto-flow/issues/242): save/load keeps the tile data of a tile layout (3.0.0) | PR [247](https://github.com/bright-fakl/carto-flow/pull/247) merged 2026-12-11 ([report](https://bright-fakl.github.io/carto-flow-dev/tile-save-load-pr/)) |
| D6 | Tilegram format 1.0 changes after the review ([decisions](https://bright-fakl.github.io/carto-flow-dev/tilegram-format-1-0-decisions/), 3.0.0): one PR on top of 250, and a separate `save()` fix | PR [259](https://github.com/bright-fakl/carto-flow/pull/259) open, stacked on 250 ([report](https://bright-fakl.github.io/carto-flow-dev/tilegram-format-pr/)); `save()` fix for [#258](https://github.com/bright-fakl/carto-flow/issues/258): PR [260](https://github.com/bright-fakl/carto-flow/pull/260) open against `main` ([report](https://bright-fakl.github.io/carto-flow-dev/save-values-pr/); conflicts with 247); specification tested by a fresh agent 2026-12-10 and the decided changes added to 259 | 247, 250, 259 and 260 merged 2026-12-11 
| D3 | New repository `tilegram-editor`: generic editor, notebook, web app and MCP use cases; the host program can restrict the kinds of edit | nothing; starts when you say so |

### G. Sphere cartograms ([#89](https://github.com/bright-fakl/carto-flow/issues/89), 3.0.0)

Study: [sphere-cartograms-study](https://bright-fakl.github.io/carto-flow-dev/sphere-cartograms-study/). All three phases are implemented. Reviewed 2026-12-10, changes decided in [sphere-3-0-decisions](https://bright-fakl.github.io/carto-flow-dev/sphere-3-0-decisions/). Order: 243, 244 and 251 merged 2026-12-10, 245, 246, 248, 252, 253 and 254 merged 2026-12-11 (255, 256 and 257 open); the sphere session fixes the blockers (Owner: sphere session, then you); you merge these PRs; follow-up PRs and a pole study. The "after 3.0.0" marks of G7 to G9 are in question: automatic projection needs those methods for world data.

| step | content | PR |
|---|---|---|
| G1 | areas on the earth: helpers and warning | [245](https://github.com/bright-fakl/carto-flow/pull/245), [report](https://bright-fakl.github.io/carto-flow-dev/sphere-helpers-pr/) |
| G2 | `local_equal_area` for methods that work on each region alone (stacked on 245) | [246](https://github.com/bright-fakl/carto-flow/pull/246), [report](https://bright-fakl.github.io/carto-flow-dev/sphere-per-region-pr/) |
| G3 | flow cartogram on the sphere, `domain="sphere"` (stacked on 246) | [248](https://github.com/bright-fakl/carto-flow/pull/248), [report](https://bright-fakl.github.io/carto-flow-dev/sphere-flow-pr/) |
| G4 | `plot_globe` for every result (stacked on 248; 3.0.0) | [252](https://github.com/bright-fakl/carto-flow/pull/252), [report](https://bright-fakl.github.io/carto-flow-dev/plot-globe-pr/) |
| G5 | centering on the data, how-to and tests per type (stacked on 252; 3.0.0) | [254](https://github.com/bright-fakl/carto-flow/pull/254), [report](https://bright-fakl.github.io/carto-flow-dev/globe-continent-pr/) |
| G6 | rotatable HTML globe (stacked on 252; after 3.0.0) | [253](https://github.com/bright-fakl/carto-flow/pull/253), [report](https://bright-fakl.github.io/carto-flow-dev/globe-html-pr/) |
| G7 | symbols of the whole earth (`layout="sphere"`) (stacked on 254; after 3.0.0) | [255](https://github.com/bright-fakl/carto-flow/pull/255), [report](https://bright-fakl.github.io/carto-flow-dev/sphere-symbols-pr/) |
| G8 | Voronoi cartograms on the sphere (`SphereBackend`) (stacked on 254; after 3.0.0) | [256](https://github.com/bright-fakl/carto-flow/pull/256), [report](https://bright-fakl.github.io/carto-flow-dev/sphere-voronoi-pr/) |
| G9 | compaction of the whole earth (`local_equal_area`) (stacked on 254; after 3.0.0) | [257](https://github.com/bright-fakl/carto-flow/pull/257), [report](https://bright-fakl.github.io/carto-flow-dev/sphere-compaction-pr/) |
| G10 | merge blockers of the review fixed (2026-12-10): main merged into the stack, 253/254 import clash; 2539 tests pass on the merged stack. Decisions: [sphere-3-0-decisions](https://bright-fakl.github.io/carto-flow-dev/sphere-3-0-decisions/) | pushed; waiting for the user to merge |
| G11 | main merged into the sphere stack after #243 and #244 (2026-12-11); #257 conflict resolved, `local_equal_area=True` returns `CompactedCoverage` (landmarks, zero targets and point rows rejected with this option, to cover in the follow-ups) | pushed; waiting for the user to merge |
| G11 | pole study (decisions section 6): (a) poles moved to empty places against (b) latitude-longitude grid with vertices moved on the sphere; recommends (b), about 600 lines in one PR on 248 | [report](https://bright-fakl.github.io/carto-flow-dev/sphere-pole-study/); (b) chosen 2026-12-10; build after the sphere PRs are merged (Owner: you, then sphere session) |
| G12 | 256 and 257 up to date with main and retargeted (2026-12-11). 256: `landmarks` rejected on the sphere; fixes `plot_globe`/`to_globe_html` raising on zero-value regions (on main until 256 merges). 255 is not to be merged (decision 2026-12-11) | 256, 257 ready for review |

### E. Release 3.0.0

| item | needs |
|---|---|
| Symbol benchmarks on `tiles` only (part of #113) | C4 |
| Comparison workflow run (#75, #80) | all of the above except the migration guide; run only after the remaining 3.0.0 issues are done |
| `migrating-to-3.0.md`, CHANGELOG review | C5 |
| Release 3.0.0; closes #159 | everything above |

### F. After 3.0.0

#209 nested group cartogram; #163, #164 rectangles; #135 water landmarks; #113 other cartogram benchmarks; #92 audience and web app; #90 anisotropy; #79 rubber sheet; #75 GSM solver (report exploration-overview is on hold for it); #220.

### Other open PRs and issues

| item | state | needs | links |
|---|---|---|---|
| PR [#237](https://github.com/bright-fakl/carto-flow/pull/237) fixes issues [#230](https://github.com/bright-fakl/carto-flow/issues/230) and [#231](https://github.com/bright-fakl/carto-flow/issues/231) (zero-size islands in the tiles layout) | merged 2026-12-09 (squash `baabe09`), #230 and #231 closed; the flow cartogram now accepts a region collapsed to a point with value zero, `TileLayout` pre-morph is not skipped; the wording of #231 (zero tile counts) could not be reproduced on `main`, the fix covers the zero-area piece | nothing | [tiles-zero-size-fixes-pr](https://bright-fakl.github.io/carto-flow-dev/tiles-zero-size-fixes-pr/) |
| PR [#232](https://github.com/bright-fakl/carto-flow/pull/232) compact-regions how-to and widened stickiness range (border cost 1 to 5) | closed 2026-12-09, superseded by #233 | decision after the study: ship compaction as is (documented as experimental), as a minimal fix, or redesigned; parameter study: [compaction-parameter-study](https://bright-fakl.github.io/carto-flow-dev/compaction-parameter-study/); redesign study done on Opus 5.5 ([compaction-redesign-study](https://bright-fakl.github.io/carto-flow-dev/compaction-redesign-study/)); recommends ZC2 (continuous release with continuation, `release` parameter, border cost 2 - stickiness); follow-up study ([compaction-followup-study](https://bright-fakl.github.io/carto-flow-dev/compaction-followup-study/)): M dropped, stickiness kept, optional coast floor, ZC2 run time 2 to 10 s alone; decisions 2026-12-08: implement ZC2 (new PR, supersedes the widened range of this PR), keep stickiness (border cost 2 - stickiness), include the bit-exact speed-ups, coast floor in a follow-up PR, M dropped; implementation: PR [#233](https://github.com/bright-fakl/carto-flow/pull/233) merged 2026-12-09 after review (docs rewritten for non-experts, code commented), report [compaction-zc2-pr](https://bright-fakl.github.io/carto-flow-dev/compaction-zc2-pr/); issues [#234](https://github.com/bright-fakl/carto-flow/issues/234) (cuts not nested in `release`; measurement done) and [#235](https://github.com/bright-fakl/carto-flow/issues/235) (run time at strength 1); coast floor: PR [#236](https://github.com/bright-fakl/carto-flow/pull/236) merged 2026-12-09; the compaction study pages are closed as led-to #233/#236, report [compaction-coast-floor-pr](https://bright-fakl.github.io/carto-flow-dev/compaction-coast-floor-pr/); penalty-force study [compaction-coast-floor-penalty-study](https://bright-fakl.github.io/carto-flow-dev/compaction-coast-floor-penalty-study/): hinge meets the floor, only a quadratic spring releases interior borders (decision open); release x floor study [compaction-floor-release-study](https://bright-fakl.github.io/carto-flow-dev/compaction-floor-release-study/): independent controls, hinge adopted in #236 (decision 2026-12-09) | [compact-how-to-pr](https://bright-fakl.github.io/carto-flow-dev/compact-how-to-pr/) |
| Issue 220 save/load for Voronoi and noncontiguous | issue | not scheduled | [#220](https://github.com/bright-fakl/carto-flow/issues/220) |

Open points in merged work: run time above about 1800 regions (3100 counties is still slow, see D3 of the removal page); one-tile hole in US states (MO/KY); the `tile_count` warning agreed with you. PR 213 (compaction): thin arms and county-scale run time; doubtful behaviors listed in its PR body (`allow_split` protects every border with open water at both ends, `coast_weight` effect depends on the coast share of vertices, peninsulas are never retracted).

## 4. Open issues, one line each

| issue | state |
|---|---|
| zero-value handling (found while verifying PR 237) | PR [#240](https://github.com/bright-fakl/carto-flow/pull/240) merged 2026-12-10; (one rule for regions without area: flow, noncontiguous, proportional, symbol; Voronoi in PR [#243](https://github.com/bright-fakl/carto-flow/pull/243), merged 2026-12-10, report [voronoi-zero-weight-pr](https://bright-fakl.github.io/carto-flow-dev/voronoi-zero-weight-pr/); compaction in PR [#244](https://github.com/bright-fakl/carto-flow/pull/244), merged 2026-12-10, report [compaction-zero-target-pr](https://bright-fakl.github.io/carto-flow-dev/compaction-zero-target-pr/) (also result object and landmarks that stay in their region; Voronoi landmarks in PR [#251](https://github.com/bright-fakl/carto-flow/pull/251), merged 2026-12-10 into the branch of 244, report [voronoi-landmarks-pr](https://bright-fakl.github.io/carto-flow-dev/voronoi-landmarks-pr/)); tiles tile_count=0 keeps no row; decided 2026-12-09: flow keeps its speck, report [partition-zero-core-pr](https://bright-fakl.github.io/carto-flow-dev/partition-zero-core-pr/)); study done 2026-12-09, report [zero-value-handling-study](https://bright-fakl.github.io/carto-flow-dev/zero-value-handling-study/): the flow cartogram has no convergence bug (a cut `n_iter` gives the large error); Voronoi and compaction `target_areas` raise for zero, `partition_geometries` shrink leaves a 0.1 % core; 3.5 to 4.5 days in total; five decisions open (Voronoi zero cell form, flow speck, compaction zero target, hint for a cut budget, iteration need) |
| [#235](https://github.com/bright-fakl/carto-flow/issues/235) compaction run time at strength 1 | no code change; the measurements go into a future performance page in the docs (like the flow cartogram performance page), then the issue is closed (decision 2026-12-09) |
| [#234](https://github.com/bright-fakl/carto-flow/issues/234) compaction cuts not nested in `release` | open, low priority, no milestone (decision 2026-12-09); occurs on equal-area South America only; a tie-breaking study only if it appears on other maps |
| [#220](https://github.com/bright-fakl/carto-flow/issues/220) save/load Voronoi, noncontiguous | after 3.0.0 |
| [#241](https://github.com/bright-fakl/carto-flow/issues/241) `from_tilegram`: load a document from another producer | opened 2026-12-09; 3.0.0, D4 (decided 2026-12-09); additive, no format change ; PR 250 open 2026-12-10 |
| [#242](https://github.com/bright-fakl/carto-flow/issues/242) save/load keeps the tile data of a tile layout | opened 2026-12-09; 3.0.0, D5 (decided 2026-12-09); needed to apply a document after `load()` ; PR 247 open 2026-12-10 |
| [#209](https://github.com/bright-fakl/carto-flow/issues/209) nested group cartogram | after 3.0.0; update references to 198, 207 |
| [#164](https://github.com/bright-fakl/carto-flow/issues/164), [#163](https://github.com/bright-fakl/carto-flow/issues/163) rectangles | your decision, later |
| [#159](https://github.com/bright-fakl/carto-flow/issues/159) tilings by isotile | closes at the release |
| [#135](https://github.com/bright-fakl/carto-flow/issues/135) water landmarks | after 3.0.0 |
| [#113](https://github.com/bright-fakl/carto-flow/issues/113) benchmarks | symbol part after C4, rest later |
| [#92](https://github.com/bright-fakl/carto-flow/issues/92), [#90](https://github.com/bright-fakl/carto-flow/issues/90), [#79](https://github.com/bright-fakl/carto-flow/issues/79), [#75](https://github.com/bright-fakl/carto-flow/issues/75) | after 3.0.0 |
| [#89](https://github.com/bright-fakl/carto-flow/issues/89) sphere cartograms | 3.0.0, work package G (decided 2026-12-10); PRs 245, 246, 248 await review |
| [#80](https://github.com/bright-fakl/carto-flow/issues/80) comparison | the run is part of the release |

The isotile repository has no open PR or issue; isotile 0.1.0 is released.

## 5. Not verified when this page was written

- The state of the isotile GUI issues (#9, #4, #6) in the `isohedral-tiling-ui` repository.

## 6. Where things live

Dev reports: this repository. Memory and decisions of earlier sessions are not part of the repository; the dates of decisions are in the reports.

## 7. Reports

Status applied 2026-12-06: 19 reports closed (the isotile design pages and release readiness, the four surface-tension pages, tile-direction, tile-quality, tile-references, tile-grouped and tile-parity as `led-to`; tile-border-weight as `no-action`; tile-contacts-prototype, tile-layout-review and tile-rules-prototype, now kind `exploration`, as `superseded`). Open reports and what happens to them:

| report | status | next |
|---|---|---|
| exploration-overview | on-hold | keep; waits for #75 |
| flow-convergence-synthesis | open | #202 closed; can be closed |
| mosaic-distance-normalisation | on-hold | `no-action` when mosaic is removed (C4) |
| remove-grid-mosaic-proposal | open | decisions D1 to D13 are made; stays open until the removal PRs are merged |

Metadata completed 2026-12-06 for tile-design-study (its `proposal.md` renamed to `summary.md`, now `superseded` by tile-single-assignment-pr), tile-editor (new `summary.md`, `led-to` tilegram-format-proposal) and the date of surface-tension-prototype. The builder gives no warnings.

## 8. Clean-up

| item | state |
|---|---|
| Untracked directories in the carto-flow checkout: `.kilo/`, `_deferred/`, `data/`, `notebooks/`, `plans/`, `src/carto_flow/mosaic_cartogram/` | `mosaic_cartogram/` is superseded (C9); the others are yours to decide, none is tracked |
| 17 agent worktrees under `.claude/worktrees` and 23 worktrees overall | remove finished ones after your confirmation |
| Remote branches of merged PRs | not deleted |
| Squash title of #181 (still says `validity="quadtree"`) | stale |
| isotile GUI: staging Space `devfakl/isohedral-tiling-ui-staging`, issues #9, #4, #6 | to check |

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
