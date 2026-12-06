---
title: "Tile map layout: design study"
description: Prototype, not part of carto-flow. Measures checked against the owner's verdicts, a different layout pipeline (equal-area morph, shape-aware assignment, exact contact repair by MILP), compared with tiles, round-2 search and grid on eleven maps.
kind: exploration
topic: symbol
project: carto-flow
related: tile-rules-prototype, tile-single-assignment-pr
date: 2026-12-03 03:12
inputs: US states, Europe, Africa, South America, Asia, North America, congressional districts of New York and California (development); Texas, Florida, Pennsylvania districts (held out, never looked at before the code was fixed). Hexagon lattice, one tile per region, one setting for all maps.
status: superseded
closed: 2026-12-06 00:45
---

> Sections 1 to 5 are the first round. After the owner's verdicts, section 6 replaces the equal-area reference as ground truth and supersedes the recommendation of section 5.

## 1. What was missing in the framing

1. **Wrong reference shape.** With one tile per region every region gets the same area. The silhouette a reader can expect is therefore not the geographic outline but the outline of an *equal-area cartogram* of the input (each region scaled to the same area). Rounds 1 to 4 measured displacement, holes and coasts against the raw geography, so dense parts (north-eastern US, Benelux, New York City) always look "displaced" and the hole rule needed an ad-hoc "large water" exemption. The flow cartogram in carto-flow builds this reference in 0.3 to 1.2 s (`MorphOptions(n_iter=200)`). In the reference, land and water are explicit: an empty tile is a sea, a bay or a gap if the reference has no land there, and a spurious hole if it has land there.
2. **Rules as a sum of penalties on a local search.** The round-2 to round-4 searches are path dependent: the result depends on which moves are tried in which order, so a new term changes unrelated maps. A global solver with the same kind of objective avoids that (section 4).
3. **Holes were treated as the defect, not as a symptom.** Filling holes by chain moves keeps the tile set and moves coastal regions inward. In the new pipeline the tile set and the assignment are chosen together, so a hole either has water under it in the reference or costs something.
4. **The published pipeline already exists.** McNeill and Hale (2017, "Generating Tile Maps", Computer Graphics Forum) and the R package `tilemaps` first transform the regions with a flow-based cartogram so that they have equal area, then fit and assign tiles; they judge layouts by location, adjacency and relative orientation (after Eppstein et al., "Improved Grid Map Layout by Point Set Matching"). I recall these details from memory; the search results confirm the three criteria and the authors' note that a salient peninsula can be lost. PR #210 has `pre_morph` as an option that is off by default; the study suggests making it the default for one tile per region.

## 2. Measures (common.py, `measures`)

All measures compare against the equal-area reference, fitted to the layout by translation and uniform scale (least squares on centroids).

| measure | definition | stands for |
|---|---|---|
| shape coarse / fine | half the summed difference between tile occupancy and reference coverage per tile, divided by n; coarse after two rounds of averaging over neighboring tiles | overall silhouette / local outline |
| wrong holes | empty tiles that are enclosed or have at least 4 of 6 neighbors used, where the reference has at least 50% land | spurious holes (water gaps are counted separately) |
| coast | edge-and-side error of rules3.py: coastal regions on the outside, facing their true side | peninsulas and coasts |
| order | mean angle between reference and layout direction to the 6 nearest regions | local relative position |
| salient touch | touching share of bordering pairs, weighted by shared border / shorter perimeter | adjacency weighted by how much it is seen |
| far contacts | touching pairs that are 3 or more steps apart in the "near" graph (neighbors, or within half a tile in the reference) | absurd contacts such as Laos and South Korea |
| rules b/p/a/o | broken essential borders / extra landmass pieces / touching landmasses / neighbors more than 90 degrees off | rules of round 2 |
| sea gap | per landmass, empty tiles to the nearest other landmass beyond max(1, reference gap) | islands pushed away (UK, Scandinavia) |

There are no fitted weights; each measure is reported on its own.

### Check against every verdict (measures_all.csv, measures_final.csv)

| verdict | what the measures say | agree? |
|---|---|---|
| Europe: round 2 looks best of tiles, round 2 and grid | shape .06/.06/.10; rules 7 broken / 0 / 11; order 24/25/33 | yes, but tiles and round 2 differ only in rule counts |
| Europe: Portugal and Spain detached is not good enough | broken border and extra piece in tiles | yes |
| Europe: Ireland+UK and Scandinavia far from the mainland | sea gap 1 in tiles, round 2 and lap; 0 in grid and milp-local | partly; it flags one landmass and does not say which |
| Europe: Italy placed well in one variant | no measure looks at Italy | no (missing measure) |
| Europe: detached Tunisia (earlier version) is a defect | "isolated" (region touching none of its neighbors) would flag it; that version was not rerun | not tested |
| US: round 2 has a hole Alabama could fill | wrong holes: round 2 1, tiles 0 | yes |
| US: would people miss Florida touching Alabama if Florida is a south-east peninsula? | not answerable by measures; a preference question | open |
| New York: shape quite different from the input | shape coarse: round 2 .12, grid .09, lap .05, milp-local .06; raw-outline shape .33 to .38 for every layout | partly: against the equal-area reference round 2 is worse; against the raw outline no layout can do well, because 13 of 26 districts are in New York City |
| California: fine | all layouts low on shape, no holes | yes |
| Asia: round 2 probably better than the others | shape, order and coast are better for tiles (.07 / 35 / .48) than round 2 (.12 / 34 / .43) except coast; round 2 wins only on rules | partly |
| Asia: Laos and Vietnam touch South Korea | far contacts 3 for round 2, 0 for every other layout | yes, it pins the defect |
| Africa: holes, shape otherwise fine | round 2: 3 wrong holes, shape .05 | yes |
| South America: OK but a hole | round 2: 1 wrong hole | yes |
| North America: challenging | order error 46 to 61 degrees for all three | yes, but the reference morph did not converge (US and Canada would need to shrink to one Jamaica), so shape numbers there are unreliable |
| A hole at a large inland water body (Black Sea) can be right | water gaps are separate from wrong holes by construction | yes; but Asia milp-local gets 3 "wrong holes" at the Arabian Sea and the Bay of Bengal, where the morph swells coastal regions into the sea: false positives |
| Filling holes by chain moves (Florida, Libya, Venezuela inland) is worse | wrong holes drop and shape fine improves (South America .22 to .17); only coast rises (.27 to .28, .26 to .29, .12 to .16) | no: only the coast measure agrees, weakly |

Conclusion: holes, absurd contacts and rule breaks are measured well. What is missing is a **landmark measure**: whether a few salient regions (peninsulas and coastal regions with a large share of coast: Florida, Italy, Denmark, Korea, the Horn of Africa, Venezuela) keep their place on the outline and their side. The coast score averages over all coastal regions and dilutes them. Proposed, not tested: weight each region by its coast share times its protrusion (distance of its centroid outside the convex hull of its neighbors) and report the worst few rather than the mean.

### Cheap ground truth

1. Pairwise choices: per map, 3 pairs (new vs round 2, new vs tiles, round 2 vs grid), shown side by side without names, the owner picks one or "same". 11 maps x 3 = 33 clicks, about 10 minutes. This is what the measures need to predict, and it is far cheaper than free-text verdicts.
2. Defect probes: two or three hand-edited variants of one layout that differ in one relation only (Florida touching Alabama vs Florida a peninsula not touching it; Scandinavia one tile vs two tiles from the mainland; Italy as a boot vs a block). Each answer settles which rule matters, instead of inferring it from whole-map verdicts.
3. Reference layouts people already accept: the NPR hex map of the US states (D. DeBelius, 2015) and similar newsroom maps. I do not trust my memory of exact tile positions, so I did not encode one. The owner (or a quick look at the published image) can type one in as a 49-row table of label, column, row in about 15 minutes; then layout agreement (relative position and adjacency) with it becomes a measure on states. There is no comparably canonical Europe tile map that I know of.
4. Show the equal-area reference next to the New York layouts and ask whether the reference itself "looks like New York". If not, the complaint is about one tile per district, not the algorithm, and the fix is a partial morph (area to the power 0.5, say), not search.

## 3. Algorithm ideas

| idea | substance | tested |
|---|---|---|
| A. Shape-aware assignment ("lap") | one Hungarian assignment over *all* lattice tiles; cost of region r on tile c = squared distance to r's centroid in the equal-area reference, in tile steps, + 1.5 x (1 - 2 x coverage of c by r's landmass + 2 x coverage by other landmasses). Tile set and assignment chosen together: land in the reference lowers the cost, water raises it. Deterministic, 0.1 s | yes |
| B. Exact contact repair ("milp-local") | starting from A, every region may move to its tile or one of its 6 neighbors. Linear terms of A, plus: each bordering pair should touch with the right side (`x[a,c] <= sum of x[b,c']` over neighbor tiles c' within 90 degrees of the true direction, plus a slack paid with weight 1 to 4 by salience, 10 for essential borders); far pairs and different landmasses should not touch (`x[a,c] + sum of x[b,c'] <= 1 + slack`, weight 2 and 4). Solved by HiGHS through `scipy.optimize.milp`, no new dependency | yes |
| B'. Wider MILP | the same over all tiles within 3 steps of the reference centroid | yes; reaches the same or slightly better objective but always runs into the 60 s limit |
| C. Simulated annealing on the objective of B | swaps and moves within 3 steps | yes; failed: 30 to 60% higher objective than B in the same time (states 6.3 vs -3.2, Asia 61 vs 40) |
| D. Position by distance to the morphed region instead of its centroid | for long regions such as the Florida panhandle | yes; no improvement, dropped |
| E. Landmark constraints | for peninsula regions, require an empty tile on their true side: `x[r,c] <= 1 - occupancy(c + d)`, linear, fits into B | no; the next thing to try for Florida, Italy, Venezuela |
| F. Partial morph | reference with area to a power between 0 and 1 | no; for the New York case |
| G. Gromov-Wasserstein matching | match the reference distance matrix to lattice distances; needs the `pot` package (new dependency), non-convex, gives soft couplings that need rounding | no; low priority, B already uses relations directly |
| H. Hierarchical placement | landmass, then clusters, then regions; for counties and other large inputs where B is too large | no; not needed for 3.0 |

## 4. Experiments

Scripts: `common.py` (maps, existing layouts, reference, measures), `newlayout.py` (lap, milp, annealing), `run.py`, `verdicts.py`, `probe_*.py`, `final_figs.py`. Run from the PR #210 worktree with `PYTHONPATH=<tile-rules-prototype>:<this folder>`.

Figures, one per map, panels: equal-area reference, tiles, round 2, grid, lap, milp-local (1-hop MILP, 30 s limit):
`fig_<map>_final.png` for states, europe, africa, s-america, asia, n-america, ny, ca and the held-out tx, fl, pa. `fig_<map>.png` show the wider MILP (60 s) instead.

| map | layout | shape coarse/fine | wrong holes | coast | order (deg) | salient touch | far contacts | rules b/p/a/o | sea gap |
|---|---|---|---|---|---|---|---|---|---|
| states | tiles | 0.06/0.12 | 0 | 0.40 | 25 | 0.86 | 1 | 0/0/0/2 | 0 |
| states | round2 | 0.05/0.13 | 1 | 0.27 | 23 | 0.89 | 0 | 0/0/0/0 | 0 |
| states | grid | 0.06/0.17 | 5 | 0.13 | 24 | 0.89 | 0 | 0/0/0/0 | 0 |
| states | lap | 0.03/0.10 | 0 | 0.20 | 20 | 0.83 | 0 | 0/0/0/1 | 0 |
| states | milp-local | 0.04/0.09 | 0 | 0.23 | 25 | 0.89 | 0 | 0/0/0/0 | 0 |
| europe | tiles | 0.06/0.21 | 1 | 0.24 | 24 | 0.82 | 0 | 1/1/3/2 | 1 |
| europe | round2 | 0.06/0.22 | 1 | 0.21 | 25 | 0.79 | 0 | 0/0/0/0 | 1 |
| europe | grid | 0.10/0.28 | 2 | 0.35 | 33 | 0.73 | 1 | 1/1/1/8 | 0 |
| europe | lap | 0.06/0.18 | 1 | 0.25 | 19 | 0.83 | 0 | 1/1/3/0 | 1 |
| europe | milp-local | 0.06/0.20 | 0 | 0.22 | 26 | 0.88 | 0 | 0/0/0/1 | 0 |
| africa | tiles | 0.05/0.12 | 1 | 0.30 | 26 | 0.80 | 1 | 0/0/1/5 | 0 |
| africa | round2 | 0.05/0.14 | 3 | 0.26 | 21 | 0.81 | 0 | 0/0/0/0 | 0 |
| africa | grid | 0.07/0.20 | 3 | 0.23 | 21 | 0.79 | 1 | 0/0/0/2 | 0 |
| africa | lap | 0.03/0.11 | 0 | 0.20 | 19 | 0.78 | 1 | 0/0/1/0 | 0 |
| africa | milp-local | 0.06/0.13 | 0 | 0.25 | 27 | 0.90 | 0 | 0/0/0/3 | 0 |
| s-america | tiles | 0.08/0.17 | 0 | 0.15 | 23 | 0.73 | 0 | 0/0/0/1 | 0 |
| s-america | round2 | 0.07/0.22 | 1 | 0.12 | 20 | 0.70 | 0 | 0/0/0/0 | 0 |
| s-america | grid | 0.13/0.29 | 0 | 0.15 | 36 | 0.80 | 0 | 0/0/0/1 | 0 |
| s-america | lap | 0.04/0.16 | 1 | 0.23 | 17 | 0.67 | 0 | 0/0/1/0 | 0 |
| s-america | milp-local | 0.10/0.20 | 0 | 0.20 | 27 | 0.88 | 0 | 0/0/0/1 | 0 |
| asia | tiles | 0.07/0.24 | 0 | 0.48 | 35 | 0.81 | 0 | 2/2/6/6 | 0 |
| asia | round2 | 0.12/0.31 | 2 | 0.43 | 34 | 0.75 | 3 | 0/0/0/0 | 0 |
| asia | grid | 0.13/0.37 | 4 | 0.46 | 45 | 0.67 | 0 | 5/1/1/11 | 1 |
| asia | lap | 0.06/0.18 | 0 | 0.34 | 21 | 0.72 | 0 | 1/1/9/1 | 0 |
| asia | milp-local | 0.07/0.27 | 3 | 0.26 | 25 | 0.86 | 0 | 1/1/0/1 | 0 |
| n-america | tiles | 0.16/0.34 | 0 | 0.48 | 52 | 0.76 | 4 | 2/2/15/3 | 1 |
| n-america | round2 | 0.11/0.51 | 0 | 0.39 | 46 | 1.00 | 0 | 0/0/1/0 | 1 |
| n-america | grid | 0.16/0.49 | 1 | 0.36 | 61 | 0.62 | 1 | 2/1/9/3 | 1 |
| n-america | lap | 0.06/0.24 | 0 | 0.38 | 14 | 0.94 | 0 | 1/1/14/0 | 1 |
| n-america | milp-local | 0.12/0.39 | 4 | 0.33 | 20 | 0.85 | 0 | 0/0/3/0 | 1 |
| ny | tiles | 0.19/0.31 | 0 | 0.32 | 39 | 0.63 | 4 | 0/0/0/4 | 0 |
| ny | round2 | 0.12/0.22 | 0 | 0.17 | 31 | 0.91 | 0 | 0/0/0/0 | 0 |
| ny | grid | 0.09/0.26 | 2 | 0.24 | 34 | 0.88 | 0 | 1/0/0/3 | 0 |
| ny | lap | 0.05/0.15 | 0 | 0.25 | 24 | 0.76 | 0 | 0/0/0/3 | 0 |
| ny | milp-local | 0.06/0.17 | 2 | 0.25 | 28 | 0.97 | 0 | 0/0/0/0 | 0 |
| ca | tiles | 0.08/0.14 | 0 | 0.47 | 30 | 0.71 | 0 | 1/0/0/7 | 0 |
| ca | round2 | 0.08/0.15 | 0 | 0.23 | 27 | 0.74 | 0 | 0/0/0/0 | 0 |
| ca | grid | 0.10/0.16 | 2 | 0.29 | 30 | 0.74 | 0 | 0/0/0/6 | 0 |
| ca | lap | 0.03/0.09 | 0 | 0.19 | 23 | 0.73 | 0 | 0/0/0/3 | 0 |
| ca | milp-local | 0.06/0.11 | 3 | 0.20 | 24 | 0.84 | 0 | 0/0/0/1 | 0 |
| tx (held out) | tiles | 0.05/0.16 | 0 | 0.14 | 29 | 0.67 | 0 | 1/1/0/5 | 0 |
| tx | round2 | 0.05/0.14 | 0 | 0.07 | 27 | 0.70 | 0 | 0/0/0/0 | 0 |
| tx | grid | 0.09/0.21 | 4 | 0.14 | 31 | 0.68 | 0 | 0/0/0/4 | 0 |
| tx | lap | 0.04/0.10 | 0 | 0.27 | 24 | 0.69 | 0 | 1/1/0/1 | 0 |
| tx | milp-local | 0.06/0.13 | 0 | 0.24 | 27 | 0.82 | 0 | 0/0/0/2 | 0 |
| fl (held out) | tiles | 0.12/0.21 | 0 | 0.14 | 29 | 0.74 | 1 | 1/0/0/2 | 0 |
| fl | round2 | 0.13/0.27 | 1 | 0.13 | 22 | 0.67 | 2 | 0/0/0/0 | 0 |
| fl | grid | 0.18/0.27 | 2 | 0.20 | 27 | 0.90 | 0 | 0/0/0/2 | 0 |
| fl | lap | 0.06/0.17 | 0 | 0.14 | 19 | 0.64 | 0 | 2/1/0/0 | 0 |
| fl | milp-local | 0.10/0.22 | 0 | 0.22 | 21 | 0.84 | 0 | 0/1/0/0 | 0 |
| pa (held out) | tiles | 0.06/0.13 | 0 | 0.17 | 22 | 0.88 | 0 | 0/0/0/1 | 0 |
| pa | round2 | 0.10/0.20 | 1 | 0.21 | 24 | 0.86 | 0 | 0/0/0/0 | 0 |
| pa | grid | 0.06/0.18 | 1 | 0.25 | 39 | 0.81 | 0 | 0/0/0/3 | 0 |
| pa | lap | 0.06/0.13 | 0 | 0.13 | 17 | 0.88 | 0 | 0/0/0/0 | 0 |
| pa | milp-local | 0.07/0.17 | 0 | 0.19 | 26 | 0.96 | 0 | 0/0/0/0 | 0 |

Run times: tiles 0.1 to 1.2 s, round 2 0.2 to 2.5 s, grid up to 0.3 s, equal-area morph 0.3 to 1.2 s, lap 0.1 s or less, milp-local 0.7 to 6 s where HiGHS proves optimality (South America, North America, New York, Florida, Pennsylvania, Europe 23 s) and the 30 s limit otherwise (states, Africa, Asia, California, Texas). With a 3 s limit most of the gain remains (objective, lap / 3 s / 30 s: states 20.0 / -1.7 / -3.2, Asia 99.7 / 42.2 / 40.2, California 79.0 / 45.0 / 45.0, Texas 69.2 / 44.1 / 36.1; Africa 47.9 / 34.9 / 21.1 is the exception). The three runs shared the machine, so times are rough.

What the figures show (my reading; the owner's judgment decides):
- milp-local removes the named defects: the US hole (Florida stays a south-east peninsula, Maine north-east), Laos and Vietnam no longer touch South Korea and China sits between Central Asia and the Koreas, Africa and South America have no holes, Portugal and Spain touch France, Ireland and the UK sit one tile off the Benelux.
- lap alone has the best silhouette and order numbers on most maps but breaks the landmass rules (Iberia split, Asia islands touching the mainland, Florida panhandle detached).
- Failures: Florida districts, milp-local leaves the panhandle (districts 0 and 1) apart from the rest: the equal-area morph stretches the panhandle so far that the objective prefers the break; with essential-border weight 100 and wider candidates (`probe_join.py`) that border holds but the landmass is still in two pieces, because landmass connectivity is not a constraint in the MILP. North America: the reference morph does not converge, so the new pipeline has a wrong target there. Asia milp-local has three "wrong holes" that are probably correct seas (false positives of the measure). The MILP stops at a time limit on half the maps, which makes the result machine-dependent unless a deterministic limit (node or work limit) replaces it. Italy is still a block, not a boot, in every layout.
- Held-out maps (Texas, Florida, Pennsylvania): no tuning was done after looking at them. Texas and Pennsylvania look as good as the development maps; Florida shows the failure above. Round 2 has zero rule breaks on all three (its search enforces them as hard rules).

## 5. Recommendation for 3.0.0

Build the one-tile-per-region path of `tiles` as: equal-area pre-morph (the existing `pre_morph`, on by default for this path) -> shape-aware assignment (A) -> 1-hop MILP repair (B) with a deterministic limit, falling back to A when the MILP has more than about 3000 variables or fails.

- Replaces in PR #210 for this path: the silhouette allocation with `compactness` (A chooses the tile set; `compactness` would only apply to `tile_count`/`group_by`), the optimal-transport reserve, `_descent.py` (contact descent, 202 lines) and the `protect_contacts` option. The grouped path (tile_count, group_by) is unchanged; this study did not look at it.
- Size: about 250 to 350 lines (cost matrix 40, MILP builder 150, fallback and options 30, tests), no new dependency (scipy's HiGHS).
- Risks: run time grows quickly with region count (not for counties; fall back to A); time-limited MILP results are machine-dependent; landmass connectivity is not guaranteed (Florida panhandle); morph failure on extreme size differences (North America) needs a fallback to raw centroids; the shape weight 1.5 and contact weights are set by reasoning, not fitted, and have not been varied.
- Before building: the owner should judge `fig_*_final.png` (milp-local against round 2 above all) with the pairwise sheet of section 2, answer the Florida/Scandinavia/Italy probes, and say whether the equal-area reference of New York looks acceptable. If milp-local does not win clearly on states, Europe and Asia, do not build it; then the cheapest 3.0 option is round 2 as the repair step.
- Next experiment if it wins: landmark constraints (E) for peninsulas, a connectivity cut for landmasses, and the landmark measure, tested on the held-out maps plus a new held-out set.


## 6. Round 2: original map first, equal-area information only where it helps

Owner's verdicts on local1 (equal-area targets) against round 2: US better; Africa better only in holes, outline a bit off; South America better in holes but Brazil boxed in; Europe similar; Asia better but China boxed in. The equal-area morph squeezes large regions (Brazil, China, India) into slivers and swells small neighbors (Suriname, Guyana), and local1 follows it. My measures of round 1 used the morph as ground truth, so they could not see this.

### What each source tells reliably

| information | from the original map | from the equal-area reference |
|---|---|---|
| which regions are on the outline, share of coast, coast side | reliable (Brazil east, China east, Italy south) | misleading: large regions become slivers and lose their coast |
| tips and peninsulas (region whose neighbors all lie within less than 160 degrees) | reliable | partly lost (India, Italy thinned) |
| relative order and direction of neighbors | reliable locally | distorted around large regions |
| borders and their length, landmasses | reliable (the morph keeps topology but not border length) | - |
| room needed in dense areas (north-eastern US, Benelux, New York City) | misleading: targets crowd, tiles spill | reliable, that is what the morph is for |
| how much of a water gap survives | misleading: a narrow strait can vanish in tile units, a wide sea stays | gaps change with the swelling; did not converge for North America |
| outline as land/water raster | over-weights large regions (Canada, Brazil cover many tiles of land) | under-weights them |

Alternatives tried: a partial morph (target area proportional to area^0.5) and a smoothed displacement (the morph's centroid displacements averaged with a Gaussian kernel of 2 tile steps, applied to the original geometry, so dense areas get room but the outline and the order change only smoothly).

### Variants (study2.py, final2.py; one setting for all maps)

All: shape-aware assignment, then the 1-hop MILP. Coast, borders, tips and landmasses always from the original map.
- (a) raw: targets and land/water raster from the original map, no morph.
- (b) raw + coast: plus the coast requirement: a region with coast share >= 0.2 keeps its neighbor tile in the direction of its coast empty, slack weight 4 x coast share (`x[r,c] + occupancy(neighbor of c on r's coast side) <= 1 + slack`, linear).
- (c) smoothed displacement + coast.
- partial morph 0.5 + coast.
- Final runs of (b) and (c) with a deterministic limit (HiGHS node limit 1: the root node and its heuristics) and up to two rounds of connectivity cuts: for each stray landmass piece, at least one border between it and the rest must touch; candidates of the regions at that border widen to 2 steps and to the tiles next to their neighbors.

New measures, all derived from the original map without names: boxed (coastal region with no empty neighbor reachable from outside), side lost (no such neighbor within 60 degrees of its coast direction), tips lost (a tip region whose neighbors in the layout no longer lie on one side, in the right direction), enclosed empty tiles.

### Region by region (fig3_<map>.png; my reading of the figures plus the named checks printed by final2.py)

| example | round 2 | local1 | (b) raw + coast | (c) smoothed + coast |
|---|---|---|---|---|
| Brazil on the east coast | yes | no (boxed) | yes | yes |
| China not boxed in | yes | no | yes | no (boxed by Mongolia, Kazakhstan, India rows) |
| Florida peninsula | yes | yes | yes, next to Alabama | yes, south of Georgia |
| Italy at a southern tip | yes | yes | yes, but it touches Spain | yes |
| India protruding south | yes | no | yes | no |
| Africa's outline | holes | narrow south | no holes; north coast stepped (Tunisia above Morocco, Libya a row lower) | no holes, flatter north coast; one notch at Sudan/Eritrea |
| no US hole | no (one hole) | yes | yes | yes |
| Laos/Vietnam not touching South Korea | no | yes | yes | yes |
| Iberia attached | yes | yes | yes | yes |
| Luxembourg near Belgium and France | France no | yes | yes | yes |
| Florida districts panhandle attached | yes | no | no (cuts could not reconnect it) | yes, after 2 cut rounds |

Counts (boxed / side lost / tips lost / enclosed, rules b/p/a/o), round 2 vs (b) vs (c):
states 4/4/3/1, 0/0/0/0 vs 1/2/5/0, 0/0/0/0 vs 3/3/2/0, 0/0/0/0; Asia 3/7/8/2, 0/0/0/0 vs 3/5/8/0, 0/0/0/2 vs 2/5/6/1, 1/0/0/1; Africa 1/1/3/2 vs 0/0/1/0 vs 0/0/3/0; Europe 0/0/4/0 vs 0/0/2/0 vs 1/1/2/1. Full lines in log_final2.txt and log2_*.txt.

Run time with node limit 1: 0.4 to 3 s per map, 4.5 to 7 s where cut rounds are needed (Florida, Asia); 0.6 to 23 s with node limit 500. Node limit 1 is deterministic and loses little on the objective (states equal, Asia 100.7 vs 94.0, Africa 52.0 vs 51.8); the optimality gap stays large, nothing is proven optimal.

Failures and limits:
- Neither (b) nor (c) wins everywhere. (b) keeps China, India and Brazil on their coasts but has the worst local order on Asia (39 degrees; the Arabian peninsula is shuffled), Italy touching Spain, New Jersey sticking out east, and the Florida panhandle detached. (c) fixes the panhandle and the Asian order but boxes China and loses India's tip.
- The partial morph behaved like (b) on most maps and boxed China; I did not pursue it.
- Connectivity is still not guaranteed: cuts with a 1-step neighborhood can fail (Florida (b), Asia (c) keeps one broken border).
- Contacts across a narrow sea (Italy-Spain) are allowed because they are only 2 steps apart in the near graph.
- North America: the equal-area reference does not converge, so (c) there is close to (b).
- The coast requirement uses one direction per region; a region with two coasts (Turkey, Mexico) counts only the mean.

### Updated recommendation

Withdrawn: the equal-area morph as ground truth for measures and as the target for the assignment (local1); "pre-morph on by default"; the shape and wrong-hole measures of section 2 as judges of quality (they reward following the morph).

Kept: the MILP framework (shape-aware assignment plus exact contact terms), solved with a deterministic node limit, and the separation of hard-ish rules (borders, landmasses, far contacts) from the target positions.

For 3.0.0: targets, land/water raster, coast requirement, borders and tips from the original map (variant b), with connectivity cuts, node limit 1. Equal-area information enters only as an option or as the smoothed displacement (c) for inputs with dense clusters (districts, north-eastern US), not by default. This replaces in PR #210 the same parts as named in section 5 (silhouette allocation with compactness, optimal-transport reserve, `_descent.py`, `protect_contacts`) for the one-tile-per-region path; about 350 to 450 lines with tests; no new dependency.

Risks: Italy touching Spain and the shuffled Arabian peninsula show that (b) still needs a direction term for near-miss contacts; connectivity is not guaranteed; the weights (shape 1.5, coast 4, contacts 1 to 4, borders 10, far 2, landmasses 4) are reasoned, not fitted; held-out maps (Texas, Florida, Pennsylvania) are small and inland-dominated.

What the owner should judge next: fig3_<map>.png, panels "(b) raw + coast, node limit 1, cuts" and "(c) smoothed + coast, node limit 1, cuts" against round 2, especially Asia, Africa and the US. If (b) is preferred but round 2 is still better on Europe and Africa, the cheapest 3.0 path is round 2 with the coast requirement and the far-contact term added to its rules.

## Outcome (2026-12-06)

The equal-area reference was withdrawn after the owner's verdicts (section 6). The tiles layout of carto-flow#215 replaced the study's prototypes.
