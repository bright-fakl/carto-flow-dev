# Review: sphere cartograms (PRs 245, 246, 248, 252-257)

Written by a review agent before the decisions in summary.md; where the two differ, summary.md counts. Scripts and figures it mentions were in a temporary folder and are not kept.

Reviewed heads: 245 `2ad7095`, 246 `48621b7`, 248 `0c96336`, 252 `89b7ce1`, 253 `c014623`, 254 `5c8d330`, 255 `45aa79a`, 256 `8ed8952`, 257 `c851afe`. All branch from `6ad12c0` (main before #249 and #240).
Legend: [run] = verified by running code, [read] = inferred from reading, [not checked].

## Verdict

The work is substantial, mostly principled and, on the inputs I tried, numerically correct: geodesic areas of the outputs match the areas the algorithms report, the antimeridian is handled in every sphere method, polar regions and 0-360 longitude input work for flow, per-region methods, symbols and compaction, and the planar path is unchanged within the known noise floor. Nothing in it is a show-stopper for the feature itself. There are, however, two merge-mechanics blockers (a silent `ImportError` when 253 and 254 are both merged, and the conflicts with #240 / #244), several real defects (Voronoi `SphereBackend` with 0-360 input and with weighted `boundary="bbox"`, `geodesic_area` for regions larger than a hemisphere, `local_equal_area` silently inverting regions larger than a hemisphere, a non-converging velocity error in the polar grid row), and a user interface that uses four different spellings for the same idea.

Merge recommendation per PR:

| PR | Content | Recommendation |
|---|---|---|
| 245 | geo_utils area helpers, projection warning | Merge after fixing `geodesic_area` for regions larger than a hemisphere (or documenting it) and the 1-element pyproj call. Mergeable on main now. |
| 246 | `local_equal_area` for noncontiguous, partition, dot density | Merge after rebase on main (4 files conflict with #240) and after re-testing point polygons; add a check that raises for regions larger than a hemisphere. |
| 248 | flow `domain="sphere"` | Merge (feature is sound); fix the polar-row velocity stencil before 3.0.0; document the pole resolution. |
| 252 | `plot_globe` | Merge. |
| 253 | `to_globe_html` | Merge only together with a fix for the `_default_view` import (breaks `import carto_flow` once 254 is in). |
| 254 | `equal_area_crs(data=)`, continent docs | Merge; see 253. |
| 255 | symbols `layout="sphere"` | Merge. |
| 256 | Voronoi `SphereBackend` | Hold or merge as experimental: wrong results for 0-360 input, weighted `boundary="bbox"` fails for few regions. |
| 257 | compaction `local_equal_area` | Merge after rebase on #244 (conflict in `compaction/api.py`). |

## Merge state [run]

`git merge-tree` against current `origin/main` (ee70949, contains #240):

- 246 and everything stacked on it conflict in `docs/explanations/noncontiguous-cartogram.md`, `noncontiguous_cartogram/algorithm.py`, `proportional_cartogram/dot_density.py`, `proportional_cartogram/partition.py`. The code conflicts are mostly import lines, but `partition.py` also conflicts where #240 added `reject_empty` / `collapsed_indices` and 246 added the `LocalProjections` conversion, so the order of these steps needs a decision. Not checked: `local_equal_area=True` with #240's point polygons after resolution.
- 257 additionally conflicts with #244 and #251 in `src/carto_flow/compaction/api.py` (#244 changes the return type of `compact_coverage`; 257's `local_equal_area` branch returns a GeoDataFrame).
- 245 merges cleanly with main and #244.
- 255, 256, 257 conflict with each other only in `docs/how-to/globe-views.md` and `CHANGELOG.md` (siblings off 254).
- **Semantic conflict, blocks merge:** 253 and 254 both branch off 252. 254 renames `carto_flow.globe._default_view` to `geo_utils.sphere._central_point`; 253's `src/carto_flow/globe_html.py:23` imports `_default_view`. Git merges both without a conflict, and the result fails at import time:

  ```
  $ python -c "import carto_flow"      # 255 + 256 + 257 + 253 merged
  ImportError: cannot import name '_default_view' from 'carto_flow.globe'
  ```

  Whoever merges the second of the two must change the import. No test catches it on either branch alone.

## 1. Clean, principled, correct, complete?

Design [read]. The split into three mechanisms is sound:
- per-region local LAEA (`geo_utils/local.py`) for methods that act on each region alone;
- a periodic Lambert cylindrical plane of the authalic sphere with a Laplace-Beltrami Poisson solve (FFT in longitude, one tridiagonal solve per wavenumber) for flow (`flow_cartogram/sphere.py`);
- native spherical computation for symbols (great-circle repulsion) and Voronoi (power diagram of `factor * cos(distance)` via a convex hull);
- per-landmass LAEA for compaction.

The plan was followed and exceeded: phases 1-3 as planned, plus the plan's "non-goals" spherical Voronoi and spherical packing (via the separate globe-views proposal). Unsupported flow options raise a `ValueError` that names them (I3 default). The plan's request "planar algorithms stay bit-identical" holds within noise (question 3).

Correctness checks [run]:
- Flow sphere, world by population, grid 256: geodesic area of each `to_geodataframe()` polygon equals its area in the plane within 1.1e-4 relative for all regions; total area conserved to 0.12 %. Reported errors are therefore true errors on the earth. The PR's claim holds.
- Laplace-Beltrami solver against spherical harmonics (my test): for Y_1^0 and Y_2^1 the velocity error is below 1 % at the median and 5 % outside the two polar rows, but **68 % in the polar row and not decreasing with grid refinement** (256, 512, 1024 all ~0.67). Cause: `flow_cartogram/sphere.py:183` takes the derivative in sin(latitude) with `np.pad(..., mode="edge")`, which halves the one-sided derivative at the pole rows; the potential itself is off by 2-6 % in the top rows. At the default grid 256 the polar row covers latitude above about 77 degrees (Svalbard, north Greenland, Canadian Arctic, interior Antarctica). Severity: should fix before 3.0.0; the morph is iterative and still converges on the tested inputs, so results are not wrong, but the flow near the poles is not what the documentation describes.
- Local LAEA (noncontiguous/partition/dots) on Russia+Fiji+USA, Antarctica, a north-pole cap, a polar-LAEA annulus, South Africa/Lesotho, zero values, Oceania, 0-360 Pacific data, Europe in EPSG:3035, world in Mollweide, NAD83: area errors below 2e-6, partitions within 0.3 % of the requested share, dots inside their region (99.8-100 %).
- Symbols sphere: world (177) in 2.6 s, circle/square/hexagon symbols, no overlapping pairs, symbol area exactly proportional to the value; pole-touching and 0-360 inputs work; 700 counties in 15 s (faster than the default packing layout, 55 s).
- Voronoi sphere, `boundary="union"`: world by population 65 s, mean 0.12 %, max 11.3 %; my independent geodesic check on South America: mean 0.20 %, max 0.59 % (reported 0.08 %; the backend measures area on a sphere with geodetic latitude, not on the ellipsoid).
- Compaction `local_equal_area`: world 41 s, areas kept within 1.7 % (1 warned region); shared borders preserved.

Completeness gaps against the plan [read]: every PR has a report page on carto-flow-dev `origin/main` (the local checkout of carto-flow-dev is behind and lacks the 252-257 pages). Pole resolution (I4) is not documented (see 4). Several earth models coexist: geo_utils uses the WGS 84 ellipsoid, flow uses the authalic sphere through a `cea` with a computed `lat_ts`, symbols use great circles on the authalic radius but draw in an ellipsoidal LAEA, Voronoi uses the unit sphere with geodetic latitude. Differences are below about 0.3 % and do not matter visually, but they make "areas on the earth" mean slightly different things per type.

Cleanliness [read]:
- `compaction/api.py:222` and `voronoi_cartogram/sphere.py:81` import `flow_cartogram.sphere.to_plane` only to run `check_input` in an equal-area plane; symbols and Voronoi import `RADIUS`, `plane_crs`, `to_plane` from the flow package. These shared sphere helpers belong in `geo_utils/sphere.py`. Side effect: compaction and Voronoi inherit flow's rejection of edges spanning more than 180 degrees of longitude.
- `flow_cartogram/options.py:207`: `domain` sits under the `# Unit scaling options` comment.
- `Layout.input_frame` (`symbol_cartogram/layouts/base.py:283`) is a new public hook on the layout base class used by one layout.

## 2. User interface

What a user types [run]:

| Type | Whole earth | Continent |
|---|---|---|
| flow | `create_flow_cartogram(world, "pop_est", options=MorphOptions(domain="sphere"))` | `af = africa.to_crs(equal_area_crs("laea", data=africa)); create_flow_cartogram(af, "pop_est")` |
| noncontiguous | `create_noncontiguous_cartogram(world, "pop_est", local_equal_area=True)` | same with `local_equal_area=True` on lon/lat, or planar on the projected frame |
| partition | `partition_geometries(world.assign(share=.3), "share", local_equal_area=True)` | either |
| dot density | `generate_dot_density(world, "pop_est", n_dots=..., local_equal_area=True)` | either |
| symbols | `create_symbol_cartogram(world, "pop_est", layout="sphere")` | projected frame + any layout |
| Voronoi | `create_voronoi_cartogram(world, weights="pop_est", backend=SphereBackend())` | projected frame |
| compaction | `compact_coverage(world, local_equal_area=True)` | projected frame |
| view | `plot_globe(result, "pop_est", view=(lon, lat))`, `to_globe_html(result, "x.html", "pop_est")` | same; projected results are converted automatically |

The continent path is straightforward and consistent: one projection call, then the unchanged planar API, then `plot_globe`. The world path is not consistent: the same intent ("do it on the earth") is spelled four ways: an options field `domain="sphere"`, a keyword `local_equal_area=True` (whose meaning differs: per region in three functions, per landmass in compaction), a layout name `"sphere"`, and a backend class `SphereBackend()`. Each fits the extension point that exists for its type, but a user has to learn all four. The results also differ in where coordinates live: flow keeps the cylindrical plane for `plot()`, `get_geometry()` and animations while `to_geodataframe()`/`to_geojson()` return lon/lat; symbols, Voronoi, compaction and the local methods return lon/lat everywhere. Result flags are named differently too: `Cartogram.domain` vs `NoncontiguousCartogram.geodesic`.

Suggestions: one keyword per entry function, for example `sphere=True` (or `domain="sphere"` everywhere), mapping internally to the backend/layout; keep `MorphOptions.domain` but accept the keyword on `create_flow_cartogram`.

New public API that could be removed or made private [read]:
- `check_geodesic_areas` and `AreaCheck`: a ratio of `geodesic_area` to a target; could go, or stay as the documented check. `area_distortion`: used for the warning; could be private.
- `SphereLayoutOptions`/`SphereLayout` exported at package level is consistent with other layouts; fine.
- `flow_cartogram.sphere.__all__` (`RADIUS`, `SphereVelocityComputer`, `displace_periodic`, `from_plane`, `plane_crs`, `sphere_grid`, `to_plane`) is not re-exported but is importable and lacks a reference page; mark private or move.
- `GlobeHTML` (a `str` subclass with `_repr_html_`) and the two modules `globe` and `globe_html` could be one module.

Small UX issues [run]: `equal_area_crs(data=world)` (default kind) raises "data centers kind='laea'; it cannot be combined with lon_0 or lat_0" although neither was passed (`geo_utils/sphere.py:64`); it could select `"laea"` itself. `to_lonlat` errors on `equal_area_crs` output name the projection `'unknown'`. A weighted center pulls France's LAEA center to (-7.1, 43.4) because of French Guiana (expected for "mean direction", worth one sentence).

## 3. Flat path unaffected?

[run] 15 representative planar cases (flow: US census Albers, Africa LAEA, US in Web Mercator, world in lon/lat; noncontiguous US and world; partition split and shrink; dot density; symbols packing and tiles; Voronoi US; compaction US and Africa), on the merge base `6ad12c0` and on the heads of 255, 256, 257 and 253:
- Everything except flow: byte-identical WKB.
- Flow: max Hausdorff distance 1e-9 to 8e-9 m. Base against base with `NUMBA_NUM_THREADS=1` differs by 3.5e-9 m, so this is the existing noise, not a change.
- Timing: unchanged within noise (e.g. flow US 3.61 s vs 3.50-3.62 s; compaction US 15.4 s vs 15.1-15.4 s). `validate_geometries` on 3108 counties: 27.6 ms vs 32.7 ms per call (area-distortion sampling).
- New warnings: only the intended one for a projection that is not equal-area (Web Mercator: "varies by 91 %"). One warning removed: `create_noncontiguous_cartogram` on lon/lat input no longer warns twice. False positives checked [run]: UK BNG 0.3 %, Germany UTM 0.4 %, France Lambert-93 0.7 %, Chile UTM 0.6 %, EPSG:9311 0.5 % (all below the 2 % threshold); Brazil polyconic 6 %, Europe in one UTM zone 13 %, Robinson 166 % warn as they should.

## 4. Documentation

[read] Docstrings and the three new docs pages (`how-to/global-data.md`, `how-to/globe-views.md`, `explanations/flow-cartogram-sphere.md`) describe behavior, use US spelling, contain no PR references, result tables or decision history, and are concise. CHANGELOG entries exist per PR. Gaps:
- The polar grid resolution is not documented: at grid 256 the outermost row spans about 77 to 90 degrees latitude, and the pole lines are fixed, so high-latitude regions are coarsely resolved and squeezed into strips along the pole (visible in the PR report's Equal Earth figure, where Antarctica becomes a line and Canada, Greenland and Russia become strips).
- Antarctica cannot leave the pole; with population it ends at 10 900 % area error (reported, so not hidden). The how-to should say to drop Antarctica for such variables.
- "Each region must be smaller than a hemisphere" (local methods) is documented but not enforced (see 5).
- `SphereBackend` docs do not say that longitudes must be in [-180, 180] or that weighted `boundary="bbox"` with few regions does not converge.
- The `domain` docstring says "plots and `get_geometry` use the equal-area plane"; the explanation page says the same. Clear, but the asymmetry itself is a UI issue (2).

## 5. Shortcuts that limit arbitrary maps

Inputs tried [run]: Russia/Fiji/USA/Canada/China (antimeridian), Oceania and a Pacific set in 0-360 longitudes, Antarctica with neighbors, a synthetic north-pole cap, a polar-LAEA disk and annulus, a band larger than a hemisphere, South Africa with the Lesotho hole, zero value (Luxembourg), tiny squares, South America (southern hemisphere), Europe in EPSG:3035, world in Mollweide, North America in NAD83, Nordic countries plus Greenland, US counties. Results not listed below were correct.

Defects:

1. **Voronoi `SphereBackend` with longitudes in 0-360** (`voronoi_cartogram/sphere.py:82`, `:97`, `:337`). Geographic input is not normalized; the land union stays in 0-360 while cells are built in [-180, 180] and clipped to it.
   ```
   pacific360 = world subset (Russia, Fiji, USA, Canada, Japan, NZ, Australia, PNG), lon shifted to 0..360
   create_voronoi_cartogram(pacific360, weights="pop_est", backend=SphereBackend())
   -> mean/max area error 32.0 / 49.6 %, converged=False (same countries in -180..180: 0.17 / 0.8 %)
   ```
   Severity: should fix before 3.0.0 (one-line normalization; flow, symbols, compaction and local methods handle the same input).

2. **Voronoi `SphereBackend` weighted `boundary="bbox"` with few regions diverges** (offsets overflow in `_owners`/`_Offsets`, sphere.py around `:115-135`; neighbor search by convex hull assumes every cell is smaller than a hemisphere).
   ```
   create_voronoi_cartogram(russia_fiji_usa, weights="pop_est", backend=SphereBackend(), boundary="bbox")
   -> mean/max 78 / 102 %, "overflow encountered in multiply"
   nad83 (USA, Canada, Mexico): mean 48 %, total cell area 1.072 x earth (cells overlap)
   oceania: 29 %; South Africa + 6 neighbors: 13.6 %; unweighted bbox and weighted union: fine
   ```
   Severity: should fix or reject before 3.0.0 (the result is flagged not converged and warned, but overlapping cells are returned).
   World (177 regions) weighted bbox works (mean 0.00 %, max 0.5 %) but took 427 s.

3. **`geodesic_area` returns the complement for polygons larger than a hemisphere** (`geo_utils/sphere.py:205`, `abs(geod.polygon_area_perimeter(...))`).
   ```
   geodesic_area(cap north of -30 deg) / earth = 0.2508  (expected 0.75)
   geodesic_area(cap north of -60 deg) / earth = 0.0675  (expected 0.933)
   ```
   Affects `check_geodesic_areas`, `NoncontiguousCartogram.area_error_pct` with `local_equal_area`, and any user check on oceans or "rest of world" regions. Severity: should fix before 3.0.0 (use the signed area of the counter-clockwise ring and add the earth's area when negative).

4. **`to_lonlat(split=False)` drops a hole that encloses a pole** (`geo_utils/sphere.py:405`: `Polygon(exterior, holes)` with both rings closed along the pole, then `make_valid`). Through it, `geodesic_area` of projected input is wrong:
   ```
   annulus 1500-3000 km around the north pole in +proj=laea +lat_0=90
   geodesic_area(projected) = 28.33e12 m2 (the outer disk); planar area 21.20e12; to_lonlat(split=True) route 21.20e12
   ```
   Severity: minor (rare input), but it is a silent wrong area.

5. **`local_equal_area` silently inverts a region larger than a hemisphere** (`geo_utils/local.py:83`: the center is the mean of the boundary vertices, which for a cap lies at the opposite pole).
   ```
   generate_dot_density(frame([cap north of -30, ...]), "v", local_equal_area=True)
   -> all dots of that region fall between -86.6 and -30.5 deg latitude, i.e. outside it
   ```
   Documented as unsupported; should raise. Severity: acceptable if documented, better to raise (cheap: compare the region's geodesic area with half the earth).

6. **pyproj called with 1-element arrays** in `_Inverse.__call__` (`geo_utils/sphere.py:352`): `DeprecationWarning: Conversion of an array with ndim > 0 to a scalar` on world data in Mollweide; becomes an error in a future NumPy. `local.py` already works around it. Severity: minor, fix before release.

7. **`to_lonlat` densification breaks shared borders** (`geo_utils/sphere.py:145`): `segmentize` of a shared edge traversed in opposite directions produces vertices that differ by rounding, so a valid coverage stops being one. Africa in LAEA: 4 rows with invalid edges before, 18 after (`densify=None`: 4); world in Mollweide: 4 -> 41. Consequences: extra coverage warnings for flow/Voronoi/compaction on projected input. Compaction output still kept 110 of 110 shared borders [run]. Severity: minor.

8. **Polar-row velocity** (see 1). Should fix.

9. Compaction builds `+rf={inverse_flattening}` without the zero guard that `local.py` has (`compaction/sphere.py:66`), so data on a spherical datum would give `+rf=0.0`. [read, not run] Severity: minor.

Hard-coded constants and tuned thresholds [read]: area-distortion warning 2 %; seam snapping 1e-9 deg; 1 m precision grids in local and compaction; Voronoi 200 exact iterations, 20 sample steps, 0.5 deg edge step, offset step `0.2*area/(pi n)` capped at 20x, push 1e-4..0.2; symbols tolerance 1e-3, 5000 cleanup iterations, 70 % attraction; compaction leaves parts under 1 % of their region untouched; `plot_globe` horizon 0.999. None looked tuned to the demo data except possibly the Voronoi offset steps, which fail for few large cells (defect 2). Symbol placement is O(n^2) in memory and time per iteration; fine for hundreds of regions, not for thousands [run up to 700].

Not found: assumptions about centering at lon 0 (0-360 data works everywhere except Voronoi), southern-hemisphere-only data (fine), non-WGS84 or projected input (fine; projected output of compaction comes back in the input's geodetic CRS, e.g. ETRS89, while others return WGS 84).

## 6. Limitations by severity

Blocks merging:
- 253 + 254 semantic conflict (`ImportError` on `import carto_flow`).
- Conflicts of 246 (and the stack) with main (#240) and of 257 with #244; the 246/#240 resolution needs a decision on order of the point-polygon handling and the local projection, and a test.

Should be fixed before 3.0.0:
- Voronoi `SphereBackend`: 0-360 input (defect 1) and weighted `boundary="bbox"` (defect 2), or reject the latter.
- `geodesic_area` for regions larger than a hemisphere (defect 3).
- Polar-row derivative in the flow velocity (defect 8).
- 1-element pyproj call (defect 6).
- Decide on one spelling for "on the sphere" across types before the API is released (2); after 3.0.0 renaming is a breaking change.

Acceptable if documented:
- Pole lines fixed in flow: Antarctica stays at the pole and shrinks into a line; high-latitude regions become strips; polar grid resolution.
- `local_equal_area` regions must be smaller than a hemisphere (better: raise).
- Voronoi sphere runtime (about 1 min for 177 countries by population) and its max error (11 % on one region with population).
- Flow sphere on a regional map works but uses a whole-earth grid (Africa or the US get few cells at the default 256).
- Several slightly different earth models (ellipsoid, authalic sphere, geodetic-latitude sphere).

Minor:
- `to_lonlat` breaking coverage by rounding (defect 7), polar hole with `split=False` (defect 4), compaction `+rf=0` (defect 9), `equal_area_crs(data=)` error text, `'unknown'` CRS name in errors, `domain` field under the wrong comment, `Layout.input_frame` public.

## Tests

[run] Full suite on the merged stack (255 + 256 + 257 + 253 on top of 254, with a local one-line shim for the `_default_view` import; based on `6ad12c0`, i.e. without #240): 2379 passed, 2 skipped, 4 xfailed in 12.5 min. The new tests cover the stated behavior; they do not cover regions larger than a hemisphere, 0-360 input for Voronoi, weighted bbox with few regions, solver accuracy near the poles, or the 253/254 combination.

## Not checked

- `local_equal_area` with #240's point polygons after the conflict resolution.
- mypy, pre-commit and the docs build.
- `to_globe_html` interaction (drag, zoom, tooltip); I rendered static screenshots of two pages in headless Chromium (world flow cartogram, world symbols): both drew correctly with a log colorbar.
- Animations of a sphere flow result.
