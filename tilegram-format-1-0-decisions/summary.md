---
title: "Tilegram format 1.0: decisions"
description: Decisions after the review of tilegram export and apply; scope of the format, changes to specification and code, and what is left out.
kind: proposal
topic: symbol
status: led-to
project: carto-flow
issue: 218
related: tilegram-format-proposal, tilegram-document-pr, tile-save-load-pr, from-tilegram-pr, tilegram-format-pr
date: 2026-12-10 22:00
inputs: review of carto-flow PRs 238, 247 and 250 (review.md in this folder); decisions made by the user one at a time on 2026-12-10.
closed: 2026-12-11 02:18
---

Where this page differs from tilegram-format-proposal or review.md, this page counts. The review has reproductions and line numbers for the defects (F1, G1 and so on).

## Scope

The document format serves a full manual tilegram creator and editor: regions, tile counts, grouping and data can change, also for editing algorithm-made tilegrams. carto-flow does not have to support all of it. The editor does not depend on carto-flow.

The format holds layout (lattice, assignment, tiles per region) and data (names, groups, `properties`). Presentation (color, symbol size and shape, labels) is chosen by whoever draws the map.

## Format changes

**Groups.** One optional `group` per region, no nesting. A group has a fixed `id`, an editable `name` and `contiguous` (default `true`; `false` means the group is only for names and properties). Each region is also checked for connectedness on its own. The number of separate pieces a region or group may have is that of its reference outlines, or 1 without outlines. There is no `parts` field. A region naming an undeclared group is invalid.

**Removed from the format:** `constraints` (including `tile_counts`), `edits`, `regions[].scale`, `color` on regions and groups, and the lattice `window`. An editor that wants to keep view settings or a history puts them in `ext`, for example `ext["tilegram-editor"]`.

**`tiles`** is the number of tiles a region is meant to have.

**`id`** stays a string. There is no `key`.

**Rings** (all of them): writers follow GeoJSON (RFC 7946): first point repeated at the end, outer rings counterclockwise, holes clockwise. Readers accept any start, either direction, open or closed.

**`crs`:** optional; WKT or an authority code such as `EPSG:5070`; absent or null is a plain plane. An editor writes it back unchanged. A reader that cannot parse it warns and ignores it. Coordinates are in the units of the `crs`, x east and y north; with a geographic `crs`, longitude and latitude in degrees.

**`center`:** a point inside the tile, for labels and scaling; writers normally use the centroid; readers use it as given.

**Relative `href`:** relative to the document file; without a file only URLs work.

**Versioning:** an editor writes back the version it read and keeps fields and `ext` entries it does not know. A program that loads a document into its own model may drop what it does not use.

**Validity.**

| invalid: a reader rejects it | valid: an editor reports it |
|---|---|
| wrong `format`, unknown major version, or `version` not written as `"major.minor"` | a region with more or fewer tiles than `tiles` |
| a required field missing, or a field of the wrong type | a region or group in too many pieces |
| two regions or two groups with the same `id` | related regions that do not touch |
| `assignment`, `relations` or a reference shape naming an unknown region, or a region naming an unknown group | holes or gaps in the map |
| a tile holding two regions | a region with no tiles placed |
| a tile reference that is not a whole number, or does not exist in an explicit lattice | |
| neighbor lists that disagree (A lists B, B does not list A) | |

## carto-flow changes

Export (`to_tilegram`):
- The `group_by` value is the group `id` and `name`.
- No `constraints`, `scale`, `window` or colors. Rings as in GeoJSON.
- `properties` includes the sizing column by default, also when other columns are passed. `name` is written only when passed; the argument keeps its name, and the docstring says it is the column holding region names.
- Takes an optional path, writes the file and still returns the dictionary.
- Values: `pd.NA` as null, `Decimal` as a number, dates as ISO 8601, a missing name is left out. `properties="Population"` (one string) is accepted.

Reading (`apply_tilegram`, `from_tilegram`):
- Accept a dictionary or a path. Apply the validity rules.
- Reject tile references that are not whole numbers.
- `apply_tilegram` rejects what it does not support (regions, tile counts, group membership, lattice, tiles outside its own layout window); the message names `from_tilegram`. It never changes the cartogram's data.
- `apply_tilegram` compares tile outlines as shapes, with a tolerance of one thousandth of a tile.
- `from_tilegram` honors `contiguous` and the per-region check, draws full tiles, warns on a `crs` it cannot parse, and names the document's `regions` (not "the data") in its messages.
- Neither keeps document fields carto-flow does not use.
- The `from_tilegram` documentation says that the index is text and shows how to convert it.

No public validator.

Documentation:
- Two pages: the format specification (every field, the rules for readers and editors, one small complete example, no mention of carto-flow, so that it can move to tilegram-editor unchanged) and carto-flow's use of it (workflow, what is exported, what is accepted, metrics).
- The JSON Schema is published with the documentation site and linked there; its id stays `urn:tilegram:schema:1`.
- Fix the `apply_tilegram` docstring (an explicit lattice from `from_tilegram` is not periodic), make the helpers shown on the reference page private, and rename the `tilegram` variables in the how-to notebook.

Test of the specification: a fresh agent writes a reader and a producer from the new specification page and the schema alone.

## Separate fix

`save()` fails for a datetime column and for a Timestamp or tuple index (on main). Open an issue and fix it in its own PR.

## Left out

- `to_tilegram(into=document)` to update an existing document: can come later without a format change.
- `tilegram_to_geojson` and `ext["carto-flow"]` from the proposal.
- Symbol shapes, a shared style section, several groupings.

## Editor requirement (for tilegram-editor)

The program that opens the editor can restrict which kinds of edit are available (for example only moving tiles). This replaces `constraints` in the document.

## PRs

Merge #247 (no defects found). Merge #250 as it is. All changes above go into one new PR on top of #250; the user reviews and merges.

## After the specification test (2026-12-10)

A fresh agent wrote a reader, editor and producers from the specification and schema of PR 259 alone ([spec-test.md](spec-test.md)). The user decided the following; it replaces the pieces rule and the validity table above where they differ.

**Pieces.** The format has no rule for the number of separate pieces of a region or group. Reference outlines are only a background. A program reports pieces as it sees fit; `contiguous` stays. In `from_tilegram`, carto-flow counts only land large enough to hold a tile, as the layout does.

**Layout area.** `apply_tilegram` accepts any tile of the lattice and extends its tile set to cover the edited tiles. The format has no `window`. Very distant tiles may be refused for size. This replaces "rejects tiles outside its own layout window".

**Wording and messages.**
- A valid document that carto-flow cannot apply is not called invalid. The specification says a program may refuse a valid document for its own reasons.
- Invalid: a tile paired with itself in `edges`; a reference shape naming an unknown group; a tile listed twice; an edge pair or tile reference that does not exist; `corner_neighbors` that disagree. The schema ties the tile reference form to the lattice type.
- A hole is a group of unassigned tiles with no way out through other unassigned tiles.
- Related regions touch when they have tiles that share an edge.
- Neighbor lists define adjacency; readers do not derive it from the polygons.
- Removing a region removes its assignment, relations and reference shapes. Region ids do not change. The order of lists has no meaning.
- A reader may refuse very large documents without calling them invalid.
- Minor versions only add optional fields; a new lattice type needs a new major version.
- Text and schema agree on `producer`, `shapes`/`href` and `contiguous`; the schema link resolves.
- `7.0` is a whole number. The tolerance for a zero area or dependent basis is stated.
