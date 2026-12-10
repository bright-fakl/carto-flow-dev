# Review: tilegram export and apply (D2), PRs 238, 247, 250

Written by a review agent before the decisions in summary.md; where the two differ, summary.md counts. Its scripts were in a temporary folder and are not kept.

Reviewed: main at ee70949 (contains the PR 238 squash 6ad12c0), PR 247 head fc08dd8, PR 250 head c246003. Both PRs merge cleanly into current main (`git merge-tree`). Their CHANGELOG looks as if it removes the #240 and #249 entries only because the branches start from 6ad12c0. A three-way merge keeps those entries.

Labels: **[run]** means verified by running code, **[read]** means inferred from reading the code, **[not checked]** means not verified.

## Verdict

The carto-flow side works. Export, apply, save/load and from_tilegram give back identical tiles and metrics on every input I tried, and invalid edits are rejected with clear messages that list all problems at once. I found no defect that blocks 3.0.0 in the code.

The document format is the weak part. The specification is a short table plus a description of what carto-flow checks. It leaves several things undefined that a stand-alone editor has to know: ring convention and winding, what `group` means, what `crs` may contain, what `scale` and `center` mean, generic validity rules, and versioning and write-back rules. Two fields have carto-flow-specific meaning: `group` is the contiguity unit of `group_by`, and group ids are internal integer codes. Format 1.0 ships with 3.0.0, so these points should be settled in the specification and schema before the release. Most of them are wording changes, not structural ones.

Recommendation per PR:
- **238 (merged):** needs follow-ups: the specification points below (before release), plus five code fixes (F1 to F5, fix soon).
- **247:** merge. No defects of its own were found. The save failures with Timestamp and MultiIndex labels already exist on main.
- **250:** merge after, or together with, small fixes: G1 (free-text `crs` crashes) should be fixed before release. G2 depends on the group-semantics decision in the format.

## 1. Completeness

Against issue 218 the work is complete [run]: export, apply, all tilings, one tile per region, `tile_count`, `group_by`, recomputed metrics, labels as ids, count, duplicate and label checks. Issue 241 is complete [run]: only the required fields are needed, both lattice kinds load, properties/name/group become columns, and references supply the geometry. Issue 242 is complete [run]: after save/load the result has the same fields, `to_tilegram` and `apply_tilegram` work, and old files load (a triangle file written by main loads on PR 247).

Missing or changed compared with the format proposal (tilegram-format-proposal):
- Region `key` (the original label as any JSON value) was dropped. The id is `str(label)`, so integer, float and Timestamp labels come back as strings from `from_tilegram` [run].
- Groups carry no `name`. Group ids are the internal integer codes `"0"`, `"1"`, `"2"`, not the `group_by` values [run]. This is listed as an open point in the PR 238 report.
- `ext["carto-flow"]` (tiling definition, tile size, layout type, skipped rows) is not written [run]. Nothing needs it today.
- "If edits and assignment disagree … the reader warns": not implemented [read].
- Validity rule "unknown group id is rejected": not implemented. A region whose group is not in `groups` loads silently [run].
- GeoJSON converter `tilegram_to_geojson(document)`: the proposal says "GeoJSON export is in 1.0". It does not exist [read]. It is not in any issue, so either the proposal is out of date or an issue is missing.
- The proposal's "Validity" section (rules for any reader) did not make it into the specification page. That page only lists what carto-flow's apply and from_tilegram check.

## 2. Functionality

### Round trips [run]

For each case I ran compute, `to_tilegram`, strict JSON (`allow_nan=False`), JSON Schema validation, my stand-alone validator, unedited `apply_tilegram`, save/load then re-export, apply after load, and `from_tilegram`, comparing metrics each time.

Cases: 25 US states (Albers) on hexagon, square, triangle, anisotropic quadrilateral (2 prototiles), IH5 (4), IH21 (6), IH93, hexagon rotated 17° with offset, `group_by`, `tile_count` with 4 zero counts, EPSG:4326, null sizing values (22 of 25 regions), a point-polygon region (UT), multipart MI, `pre_morph`, compactness 1 with `components="connected"`, and integer, float, Timestamp and tuple index labels.

Results:
- Every case gives symbols identical to 0 area difference, the same metrics, and the same symbol order.
- Re-export after save/load is identical.
- `from_tilegram` metrics equal the computed ones.
- Documents are strict JSON and valid against the schema.
- Duplicate labels, and the labels `1` and `"1"`, are rejected with a clear message.
- `tile_count` together with `group_by` is rejected by the layout itself.
- The four proposal example files and the PR 238 example load with `from_tilegram`.
- Save/load fails for Timestamp and tuple labels and for a datetime column, on main as well (`TypeError: Object of type Timestamp is not JSON serializable`; `ValueError: Length of values (6) does not match length of index (2)`). This comes from `save()` and existed before these PRs. It does break the "apply, then save" workflow for such data. Fix soon, in a separate issue.

### Hand edits on the computed path (apply_tilegram) [run]

These behave as they should:
- Accepted: move to an empty tile (pockets go to 1), swap, reordered keys, regions and assignment, only the required fields, version 1.7 with unknown fields, dropped `window`, dropped `tiles`, emptied `neighbors`, coordinates rounded to 3 decimals.
- Rejected with clear messages: an added tile ("'WA' has 2 of 1"), a removed tile, a tile outside the window, a tile used twice, a renamed id, a changed `tiles`, `"free"` counts, a 3-item entry, an integer region id, `"Tilegram"`, version 2.0, an extended window, an empty assignment, an extra region, a basis scaled by 0.1 %, several problems at once.

Defects:

**F1. Non-integer tile references are truncated without a message** (PR 238). `src/carto_flow/symbol_cartogram/tilegram.py:328` (main), `:339` (PR 250): `tuple(int(x) for x in ref)`.
- Repro: `d["assignment"][0][0] = [0.4, 2.4, 0.4]`, then `c.apply_tilegram(d)` gives "OK, correct=20". The tile is read as `[0, 2, 0]`. String refs `["0","2","0"]` are accepted too, and the same happens in `from_tilegram`.
- An editor bug that writes fractional cells would go unnoticed.
- Severity: fix soon.

**F2. The lattice comparison rejects equivalent prototile rings** (PR 238). `tilegram.py:296-303`: `np.shape` equality plus vertex-by-vertex `allclose`.
- Repro: append the first point to close the ring, rotate the start vertex, or reverse the ring. Each gives "the lattice differs from the lattice of the cartogram (tiling, tile size or position)".
- Rounding to 6 significant digits is also rejected, because the tolerance is 1e-6 of a tile and Albers coordinates are about 1e6.
- The document path (`tilegram_import.py:446-452`) normalizes and accepts a closed ring, so the two paths disagree.
- Severity: fix soon. Compare normalized polygons and state the ring convention, see P1.

**F3. Re-export after apply loses what the editor added** (PR 238). `apply_tilegram` and `build_tilegram` (`tilegram.py:413ff`, `214ff`).
- Repro: apply `edited | {"ext": {...}, "title": "mine"}` with one `edits` entry, then `to_tilegram()`. The result has no `edits`, no `ext` and no `title`. `name` and `properties` are also gone unless they are passed again.
- In an export, edit, apply, export, edit loop the edit history and the editor's `ext` are lost. The specification says "A reader returns unknown fields and every `ext` entry unchanged" and the proposal says "Edits are appended". On the document path (PR 250) `edits` are kept but `ext` and other new fields are dropped (`tilegram_import.py:478`).
- Severity: fix soon. Either keep the applied document's non-core fields on the result, or say in the specification that a producer may drop them on apply.

**F4. Group ids are meaningless codes** (PR 238). `tilegram.py:237, 271`.
- Repro: `group_by="Region"` gives `groups: [{"id":"0"},{"id":"1"},{"id":"2"}]`, with no name and no Region value. `from_tilegram` turns them into a `group` column with `"0"`, `"1"`, `"2"`.
- Severity: fix soon. Write the group value as the id, or at least as `name`.

**F5. Lossy conversion of property values** (PR 238). `tilegram.py:156-169`, `:244`.
- Repro, observed values: `pd.NA` becomes `"<NA>"` (a string, not null), `Decimal("1.5")` becomes `"1.5"`, a Timestamp becomes `"2020-01-02 00:00:00"` (not ISO 8601), and a NaN name becomes `"nan"`. `inf` correctly becomes null.
- Severity: minor.

**F6. Lenient version parsing.** `tilegram.py:370`. `"1.x"`, `"1"` and the number `1.0` are accepted [run]. The schema requires `"^[0-9]+\.[0-9]+$"`. Severity: minor.

**F7. `properties="Population"` (a string) is iterated character by character.** The error is "Column 'P' is not in the input GeoDataFrame" [run]. Severity: minor.

### from_tilegram (PR 250) [run]

I loaded documents written from scratch by my stand-alone producer, which imports nothing from carto-flow: a hex grid without a window, a running-bond brick lattice (anisotropic) with a window, a rhombille lattice (3 prototiles, neighbors computed from the geometry), and an explicit Voronoi lattice with groups. All four load, plot, apply their own export and save/load. Plotting by a property column works.

Defects:

**G1. A free-text `crs` crashes.** `tilegram_import.py:273` and `:406`. `crs` goes straight to geopandas and pyproj.
- Repro: `d["crs"] = "a local grid in millimetres"`, then `SymbolCartogram.from_tilegram(d)` raises `CRSError: Invalid projection ... unrecognized format`.
- The schema allows any string ("as text (for example WKT)").
- Severity: fix before release, with P3.

**G2. Regions of a group are not checked for contiguity.** `tilegram_import.py:321-331` combined with `tilegram.py:_measure`.
- Repro: explicit lattice with region M in 2 pieces. With groups (L and M in g1) the result is `split=0, converged=True`. After deleting `groups` and `group`, it is `split=1, stray=5, converged=False`.
- For a document from another producer, `group` (for example a legend category) silently turns off the per-region split check.
- Severity: depends on P2.

**G3. Region `color` is ignored when plotting.** The specification lists `color`; `from_tilegram` neither uses nor documents it. All tiles were drawn in one default color. Severity: minor.

**G4. Loose checks of optional fields:**
- `scale: "big"` raises a bare `ValueError: could not convert string to float` instead of the "Invalid tilegram document" message (`:333`).
- `relation.weight = 7` is accepted although the schema maximum is 1.
- A region naming an undeclared group is accepted.
- Severity: minor.

**G5. The two apply paths disagree.**
- Closed rings: accepted on the document path, rejected on the computed path (F2).
- A dropped `window`: rejected on the document path with "the lattice differs from the lattice of the cartogram", accepted on the computed path.
- Severity: minor.

**G6. Misleading message on the document path.** Renaming WA to Washington gives "the assignment names regions that are not in the data: WA" and "'Washington' has 0 of 1". Here "the data" means the new document, because `_read(document)` runs before the comparison (`tilegram_import.py:439`). The computed path's message ("regions of the data missing from the document: WA / regions that are not in the data: Washington") is the right one. Severity: minor.

**G7. Integer ids become text.** Region ids are text, so a carto-flow document with integer labels comes back with the index `'0', '1', …` [run]. This is a consequence of dropping `key`. Severity: minor.

**G8. Shapes that are only `group` shapes are ignored, and a reference with `href` is not read.** Both are documented. No defect.

### PR 247 [run]

Save/load re-export is identical for all the tilings and options above. Triangle and hexagon files written by main load, with the documented message for files that hold no tile set. Its own tests pass (see the test section). No defects specific to this PR.

## 3. User-friendliness [run]

The workflow a user types:

```python
doc = c.to_tilegram(properties=[...], name="State Name")
json.dump(doc, open(p, "w"))
# edit
e = c.apply_tilegram(json.load(open(p)))
e.plot("Population")
e.save(...)
```

What works:
- The names are clear and consistent with `to_geojson`. They are methods of `SymbolCartogram`, with keyword-only options.
- `tilegram_schema` is importable from `carto_flow.symbol_cartogram`.
- Error messages list every problem, name tiles and regions, and are cut off after 10 items.
- A wrong layout gives "A tilegram needs a cartogram made with layout='tiles'."

Friction:
- There is no file handling. `to_tilegram` and `apply_tilegram` take only dicts, and passing a path gives `TypeError: A tilegram document must be a dictionary.` This is a small cost, but `to_geojson` accepts a path, so the two APIs are inconsistent.
- `name` means a column name, which is easy to misread as a display name.
- By default no properties are exported, so an editor shows only ids.
- No validator is exposed. `tilegram_schema()` returns the schema, but there is no `validate_tilegram(doc)`. Editors and users need `jsonschema` plus their own semantic checks.
- After apply, a second export needs `properties` and `name` again (F3).
- Iterating means re-reading the file each time. There is no warning when the document's `edits` disagree with the assignment.

## 4. Documentation [read, partly run]

The specification page (`docs/explanations/tilegram-document.md`) is concise, factual, in US spelling, and free of PR references and result tables. Its examples match the API.

Problems:
- As a specification it is too thin. The "Document" section is a field table. It does not state the ring convention, winding, meaning of `center`, unit and reference of `scale`, color syntax, `crs` syntax, the base for a relative `href`, whether neighbor lists must be symmetric and complete, the meaning of `edits` from/to null (only in the schema), generic validity rules, or what an editor may change. See P1 to P7.
- `groups` is described as "the groups of `group_by`", which is a carto-flow term in the format part.
- The page mixes the format specification with carto-flow behavior. That is acceptable while the specification lives in carto-flow, but the format part should be a separate section so that it can move to `tilegram-editor` unchanged.
- PR 250 page: "`to_tilegram` returns the document … with … every other field unchanged". In fact `producer` is replaced (`tilegram_import.py:515`) [run]. Minor.
- `apply_tilegram` docstring (`result.py:685`, PR 250): "the lattice is the periodic lattice of this cartogram". This is false for a cartogram made by `from_tilegram` with an explicit lattice [run]. Minor.
- The reference page `docs/reference/symbol_cartogram/tilegram.md` (PR 250) renders the whole `tilegram_import` module, including the internal helpers `layout_from_document`, `apply_to_document_cartogram` and `export_document`, which are not underscore-prefixed. Minor [read; mkdocs build not checked].
- The specification links the schema as a GitHub blob on `main`. There is no stable URL for `urn:tilegram:schema:1`. Minor.
- The how-to notebook and migration guide use `tilegram` as a variable name for a tile-map cartogram. This is a little confusing next to "tilegram document". Minor.

## 5. Generality for an editor that knows nothing of carto-flow (most important)

Method: using only the specification page and the schema, and before reading carto-flow's format code, I wrote `work/tgedit.py`, a stand-alone reader that imports nothing from carto-flow. It loads a document, validates it with jsonschema plus semantic checks, draws it, computes adjacent regions and region components, swaps and moves tiles, records `edits` and writes the file. It also checks the declared neighbors against the polygon geometry.

I also wrote `work/produce.py`, four producers written from scratch: hex grid, brick (anisotropic), rhombille with 3 prototiles, and explicit Voronoi.

Results [run]:
- The reader worked on carto-flow exports for every tiling. Declared neighbors and corner neighbors match the geometry for hexagon, triangle, IH5, IH21 and IH93 (the first IH21 mismatch was my own absolute tolerance).
- Region adjacency computed by the editor works. For hexagons, 22 of 109 `relations` do not touch and 26 touching pairs are not listed, which is informative for an editor.
- Edits made with the stand-alone editor apply in carto-flow.
- The scratch documents load in `from_tilegram`.

So the core model (periodic or explicit lattice, string ids, the assignment as source of truth) is general enough.

Points where I had to guess, or where specification, schema and files disagree:

**P1. Ring convention.** Not specified.
- carto-flow writes prototile rings open (`tilegram.py:140` drops the last point) and reference rings closed (GeoJSON style).
- Winding is mixed: in IH5, prototiles 2 and 3 are clockwise while 0 and 1 are counter-clockwise.
- apply rejects closed, rotated or reversed prototile rings (F2).
- Action: say "rings are not closed, any start vertex, any orientation; readers compare normalized polygons", or require counter-clockwise. **Change the format (specification text) before release.**

**P2. What `group` means.**
- The specification says "the groups of `group_by`". carto-flow treats a group as the contiguity unit, and a region inside a group may then be split (G2).
- Group ids are internal codes without names (F4).
- An editor cannot tell whether to validate contiguity per region or per group, or whether groups are only a legend.
- Action: define groups generically, for example "a set of regions that should form one connected block; regions are also checked individually unless …", or add a `constraints` key for the contiguity unit. **Change the format before release.**

**P3. `crs`.** "Coordinate system of the plane as text (for example WKT)". carto-flow writes WKT2, accepts only what PROJ parses, and crashes on anything else (G1). For a geographic CRS the "planar" plane is longitude and latitude in degrees. The specification should name the accepted forms (WKT or `AUTHORITY:CODE`, or null), and readers must not fail on other text. **Change the format before release.**

**P4. `scale` and `center`.**
- `scale` is "symbol size relative to its tile". It is in fact a linear factor about the tile centroid: from_tilegram with `scale=0.5` gives 0.25 of the area [run]. carto-flow writes 0.952, which is the 5 % spacing.
- Unstated: linear or area, about which point, and whether it may exceed 1 (with `size_normalization="total"` it can).
- `center` is the polygon centroid in carto-flow's output, but the specification does not say whether it is a label point or a centroid, and from_tilegram ignores it.
- Action: define both. **Change the format before release**, since these are display semantics an editor needs.

**P5. Validity rules for any reader.** The specification only lists carto-flow's checks. A generic rule set is needed:
- assignment ids are in `regions`, and a tile appears once;
- tile refs are integers of the lattice's kind;
- group ids are in `groups`;
- relation ids are in `regions`;
- neighbor offsets are symmetric (I had to assume they are);
- window refs are valid;
- fixed counts.

The proposal had this section. **Change the format (specification text) before release.**

**P6. Versioning and what an editor may change.** "Reject an unknown major, accept unknown fields of a newer minor" is not enough:
- It does not say which version an editor writes back when it edits a 1.3 document while knowing only 1.0.
- There is no must-understand mechanism. A future 1.x constraint, such as "regions fixed" or "window is a hard limit", would be ignored by a 1.0 editor that then writes a document the producer rejects.
- The document does not state that the region set, the lattice and the window are fixed for carto-flow's apply. An editor learns this only from the producer's error.
- Action: add a rule ("write back the version you read; unknown fields are preserved") and either a `constraints` list that readers must reject when unknown, or explicit keys now, for example `regions: fixed`, `lattice: fixed`. **Change the format before release.** These are the expensive ones to add later.

**P7. Minor specification gaps.**
- `color` syntax (CSS color?).
- `href` base (relative to the document file?).
- `edits` from/to null meaning add or remove (only in the schema description).
- Units are not stated (implicitly those of `crs`).
- Coordinates are absolute map coordinates (about 1e6 m in Albers). An editor that renders with float32 (WebGL) loses about 0.1 m, harmless for drawing. But writing the lattice back reformatted breaks apply (F2).
- These can be fixed in 1.x.

**P8. Self-containedness.** Drawing, adjacency, validation and editing need nothing outside the document. Exceptions: `href` references, and symbol styling beyond `scale` (carto-flow's symbol shape, spacing and colors are not exported). Nothing carto-flow-specific is needed to edit. Identity is stable only as `str(label)`; the original label type is lost (G7). An optional `key` can be added in 1.1 without breaking anything.

What an editor cannot do with a 1.0 document as written today:
- Show meaningful group names.
- Know whether contiguity applies per region or per group.
- Use producer colors (none are written).
- Know which parts it may change beyond the assignment.
- Resolve a relative `href` reliably.
- Round-trip its own `ext` and `edits` through carto-flow's apply and re-export.

Must fix before 1.0 ships (in the specification and schema text, little or no code): P1, P2, P3, P4, P5, P6.

## Tests

PR 247 and PR 250, files `tests/test_symbol_cartogram_*tilegram*.py`: PR 247: 50 passed. PR 250: 89 passed [run]. I did not run the full suite: a broad `-k` selection competed with another agent's pytest and was stopped.

## Not checked

- mkdocs build and rendering.
- Documents with thousands of regions.
- Curved isohedral tiles in the document.
- Concurrent editing.
- Performance of `from_tilegram` near the 200,000-tile limit (only the error path for far-apart tiles was run).
- The full test suite.
- The PR reports' figures.

## Files

- Stand-alone reader/editor: /tmp/claude-1000/-home-fakl-carto-flow/8dfb0fb5-45f2-4549-b983-14b57d7046ea/scratchpad/tilegram/work/tgedit.py
- Producers: /tmp/claude-1000/-home-fakl-carto-flow/8dfb0fb5-45f2-4549-b983-14b57d7046ea/scratchpad/tilegram/work/produce.py
- Round-trip matrix: /tmp/claude-1000/-home-fakl-carto-flow/8dfb0fb5-45f2-4549-b983-14b57d7046ea/scratchpad/tilegram/work/matrix.py
- Edit cases: /tmp/claude-1000/-home-fakl-carto-flow/8dfb0fb5-45f2-4549-b983-14b57d7046ea/scratchpad/tilegram/work/edits.py
- from_tilegram cases: /tmp/claude-1000/-home-fakl-carto-flow/8dfb0fb5-45f2-4549-b983-14b57d7046ea/scratchpad/tilegram/work/fromtg.py
