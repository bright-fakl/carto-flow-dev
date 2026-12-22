---
title: Rectangles in the centroid and packing layouts
description: Study of rectangles with one or a per-region aspect ratio (issues 163 and 164), with a working prototype
related: rectangle-symbols-pr2, rectangle-aspects
kind: exploration
topic: symbol
project: carto-flow
date: 2026-12-20
status: led-to
closed: 2026-12-22 00:01
---

# Rectangles in the centroid and packing layouts

## Recommendation

Support rectangles by giving both layouts one shared pair geometry in which a pair has a reach: one number for circles (sum of radii) and two for axis-aligned boxes (sums of half-widths and half-heights). Squares are boxes with equal extents, so there is no separate square path and no special case for a uniform ratio. Carry a per-region ratio as a per-symbol canonical symbol (`LayoutResult.symbol_of(i)`), which already exists for tilegrams. `Transform` then keeps its scalar scale, which removes the largest item in the scope of issue 164.

A prototype does this. Circle and square results are bit-identical to the current main branch in 8 of 8 runs (US states and Europe, both layouts, both shapes). `aspect=1` gives the same positions as `shape="square"`, and a constant column gives the same positions as the number.

## What the two layouts assume about circles and squares

| Area | Assumption | Change needed |
| --- | --- | --- |
| Sizing | Area-equivalent radius; squares use `sqrt(pi)/2` times the radius as half-side | Half-width `q*sqrt(a)`, half-height `q/sqrt(a)`, with `q` the square half-side |
| Placement | Start at centroids; no shape assumption | None |
| Overlap removal | Both layouts have their own copy of the circle and square helpers; squares are a boolean switch | One shared module |
| Contacts and tangency (packing) | Compare one distance with one radius sum | Compare along the deciding axis |
| Topology and attraction forces | Center directions; radius only as a length scale | Use `sqrt(hx*hy)` as the scale |
| Bounding box, area weights, drift statistics | One radius | Per-axis extents for the bounds, `sqrt(hx*hy)` elsewhere |
| Result | One canonical symbol, one scalar scale per symbol | Per-symbol canonical symbol for differing ratios |
| Styling | Fits the styled symbol inside the canonical symbol | None; see the limitations |
| Serialization | Class name of the canonical symbol and its parameters | `aspect` parameter and an `aspects` array |
| Adjacency | Computed from the input regions, independent of shape | None |
| Plotting | Draws the styled polygons | None |
| Sphere mode | Distances are arcs; `shape="square"` raises | Rectangles raise in the same way |

## Design

### Pair geometry

```python
def pair_axis(diff, reach, spacing):                # boxes
    return (np.abs(diff) / (reach + spacing)).argmax(axis=1)      # scaled-offset rule
    # or: (np.abs(diff) - reach).argmax(axis=1)                   # smaller-penetration rule

def measure(diff, euclidean, reach, spacing):
    if reach.ndim == 1:                             # circles, plane or sphere
        return euclidean, reach
    rows = np.arange(len(diff))
    axis = pair_axis(diff, reach, spacing)
    return np.abs(diff)[rows, axis], reach[rows, axis]

def expansion_factors(diff, euclidean, reach, spacing):
    offsets = euclidean if reach.ndim == 1 else np.abs(diff)
    factors = np.divide(reach + spacing, offsets, out=np.full(offsets.shape, np.inf), where=offsets > 1e-10)
    return factors if reach.ndim == 1 else factors.min(axis=1)
```

The callers keep their structure: overlap count, global expansion, pairwise separation, sequential cleanup, tangency and topology gaps, and contact reaction all read a distance and a reach. The spacing is added by the caller, as before; adding it in another order changes packing results through floating-point rounding.

### Per-region ratio

```python
class RectangleSymbol(Symbol):
    def __init__(self, aspect=1.0):
        self.aspect = float(aspect)

    def unit_polygon(self):                          # area 1, like the unit square
        x, y = np.sqrt(self.aspect) / 2, 0.5 / np.sqrt(self.aspect)
        return Polygon([(-x, -y), (x, -y), (x, y), (-x, y)])

# LayoutResult
def symbol_of(self, i):
    return self.canonical_symbol if self.aspects is None else RectangleSymbol(self.aspects[i])   # cached
```

`_symbol_size` stays one number, the half-side of the square with the same area.

### The axis along which two rectangles separate

For squares the two rules are the same. For rectangles they differ: the smaller-penetration rule moves each pair the least, and the scaled-offset rule (the one proposed in issue 164) keeps the side on which a neighbor lies relative to the shape. For a uniform ratio in the centroid layout the scaled-offset rule gives the same metrics as running squares in coordinates stretched by the ratio.

![Europe, ratio 1.6: the two axis rules and the stretched-coordinate alternative](europe_rules.png)

| Europe, ratio 1.6 | displacement | adjacency kept | mean angle (deg) | wrong direction |
| --- | --- | --- | --- | --- |
| packing, smaller penetration | 1.50 ± 0.09 | 0.63 ± 0.02 | 16.3 ± 1.2 | 0.084 ± 0.025 |
| packing, scaled offset | 1.59 ± 0.01 | 0.59 ± 0.02 | 12.6 ± 0.1 | 0.026 ± 0.000 |
| centroid, smaller penetration | 0.90 ± 0.02 | 0.50 ± 0.02 | 21.8 ± 0.1 | 0.128 ± 0.000 |
| centroid, scaled offset | 1.16 ± 0.01 | 0.53 ± 0.00 | 17.1 ± 0.0 | 0.077 ± 0.000 |

On US states the differences are small and go both ways. The recommendation is the scaled-offset rule, because keeping directions is the purpose of the layouts; it can cost displacement.

### The three rules compared

A third rule pushes a pair apart along the line through the two centers. The distance at which two boxes touch along that line is the smaller of `reach_x / |ux|` and `reach_y / |uy|`, where `u` is the unit vector between the centers; it chooses the same axis as the scaled-offset rule. The two axis rules push along one coordinate axis.

Ratio 1.6, one run each (the packing layout varies by about 0.02 in adjacency and 1 degree in angle between runs of nearby spacing values). No run had overlaps and all converged. Displacement / adjacency kept / mean angle change in degrees / share of wrong directions / fill:

| Rule | Europe, centroid | Europe, packing | US states, centroid | US states, packing |
| --- | --- | --- | --- | --- |
| smaller penetration | 0.89 / 0.51 / 21.8 / 0.128 / 0.59 | 1.46 / 0.62 / 16.7 / 0.090 / 0.64 | 0.60 / 0.41 / 18.4 / 0.083 / 0.53 | 1.00 / 0.49 / 14.1 / 0.018 / 0.54 |
| scaled offset | 1.16 / 0.53 / 17.1 / 0.077 / 0.59 | 1.61 / 0.58 / 12.7 / 0.026 / 0.66 | 0.56 / 0.42 / 19.0 / 0.064 / 0.52 | 1.03 / 0.52 / 14.3 / 0.018 / 0.56 |
| centroid line | 0.72 / 0.50 / 43.8 / 0.397 / 0.64 | 1.38 / 0.62 / 14.7 / 0.051 / 0.65 | 0.44 / 0.48 / 20.9 / 0.138 / 0.58 | 0.87 / 0.52 / 14.0 / 0.037 / 0.59 |

With the bounding-box ratios the centroid line gives angles of 31.8 (Europe, centroid), 13.6 (Europe, packing), 20.6 (US states, centroid) and 16.2 degrees (US states, packing), against 18.6, 12.1, 14.2 and 11.5 for smaller penetration.

The centroid line moves symbols least in every case and fills the map more in most. It keeps neighbor directions worse in the centroid layout, clearly so on Europe, which is the opposite of what the geometry suggests. The cause was not investigated.

Packing layout, Europe:

![Europe, packing layout, three rules](rules3_europe_packing.png)

Centroid layout, Europe:

![Europe, centroid layout, three rules](rules3_europe_centroid.png)

Packing layout, US states:

![US states, packing layout, three rules](rules3_us_packing.png)

Centroid layout, US states:

![US states, centroid layout, three rules](rules3_us_centroid.png)

### Alternative: stretch the coordinates

Dividing the x coordinates by `sqrt(a)`, multiplying y by `sqrt(a)`, running the square layout and mapping back gives exact rectangles with no library change. It works for one ratio only, and in the packing layout it also stretches the isotropic attraction forces and the adjacency detection. It is not recommended as the implementation. It is a usable workaround today.

## Public API

| Option | Form | For | Against |
| --- | --- | --- | --- |
| A (recommended) | `PackingLayout(shape="rectangle", aspect=1.6)`; `aspect` also a column name, an array, or `"geometry"` | One place for one concept; presets can carry it | A layout option that names a data column |
| B | `create_layout(..., aspect=...)` next to `size` | Data arguments stay together | `aspect` must be rejected for circles; presets cannot carry it |
| C | Number on the layout, column and `"geometry"` on `create_layout` | Separates configuration from data | Two places for one concept |
| D | `shape=RectangleSymbol(1.6)` | No new option | No natural form for a per-region ratio |

Size mapping: the area is proportional to the value and the ratio sets width and height. Two columns for width and height would be a different chart (area equals their product) and is not proposed.

### Definition of `"geometry"`

| Definition | World range (equal-earth plane) | Notes |
| --- | --- | --- |
| Bounding box of the whole region | 0.26 to 119 | Fiji is 119 because it spans longitude 180; with this definition the packing layout reported no convergence |
| Bounding box of the largest polygon | 0.26 to 3.5 | No clipping needed in this data set |
| Second moments of area | 0.21 to 80 | Also affected by far parts; diagonal shapes come out near 1 |

US states range from 0.42 to 2.9 with the bounding box, the same for the largest polygon. The ratio depends on the coordinate system of the input. The recommendation is the bounding box of the largest polygon, without clipping.

## Measurements

Metrics:

- overlaps: pairs whose intersection exceeds 0.1 % of the smaller symbol area (0 in every run);
- displacement: mean distance from the region centroid, in units of the square root of the mean symbol area;
- adjacency kept: fraction of neighboring regions whose symbols are within 0.1 of that unit;
- angle: mean change of direction between neighbors; wrong direction: fraction changed by more than 45 degrees.

US states and Europe, packing layout, mean ± standard deviation over 7 spacing values from 0.03 to 0.07. The packing layout is sensitive to small input changes, so single runs differ by about this much. Rectangles here use the scaled-offset rule for ratio 1.6 and the smaller-penetration rule for the bounding-box ratios (the two rules differ by less than the spread there). Bounding-box and moment ratios are clipped to 1/3 to 3.

| US states | displacement | adjacency kept | angle (deg) | wrong direction |
| --- | --- | --- | --- | --- |
| circle | 0.96 ± 0.03 | 0.57 ± 0.03 | 14.6 ± 0.3 | 0.031 |
| square | 1.03 ± 0.01 | 0.53 ± 0.01 | 15.2 ± 0.1 | 0.051 |
| rectangle 1.6 | 1.03 ± 0.01 | 0.51 ± 0.01 | 14.3 ± 0.1 | 0.016 |
| bounding box | 0.93 ± 0.02 | 0.54 ± 0.02 | 11.7 ± 0.3 | 0.018 |
| moments | 0.96 ± 0.02 | 0.51 ± 0.02 | 12.3 ± 0.5 | 0.022 |

| Europe | displacement | adjacency kept | angle (deg) | wrong direction |
| --- | --- | --- | --- | --- |
| circle | 1.31 ± 0.02 | 0.62 ± 0.02 | 13.4 ± 0.6 | 0.022 |
| square | 1.56 ± 0.05 | 0.57 ± 0.02 | 13.5 ± 0.3 | 0.035 |
| rectangle 1.6 | 1.59 ± 0.01 | 0.59 ± 0.02 | 12.6 ± 0.1 | 0.026 |
| bounding box | 1.38 ± 0.08 | 0.60 ± 0.03 | 12.0 ± 0.1 | 0.018 |
| moments | 1.31 ± 0.11 | 0.63 ± 0.03 | 11.4 ± 0.5 | 0.013 |

World countries (176), one run each, with the same choice of axis rule per row as above. In the packing layout the scaled-offset rule gave 1.57 / 0.57 / 17.5 for the clipped bounding box, so a single world run does not separate the rules:

| World | packing: displacement / adjacency / angle | time (s) | centroid: displacement / adjacency / angle | time (s) |
| --- | --- | --- | --- | --- |
| circle | 1.32 / 0.59 / 16.7 | 2.8 | 0.35 / 0.54 / 20.7 | 4.7 |
| square | 1.59 / 0.56 / 18.0 | 6.8 | 0.62 / 0.49 / 18.2 | 7.5 |
| rectangle 1.6 | 1.41 / 0.55 / 18.5 | 8.6 | 0.80 / 0.45 / 19.7 | 7.7 |
| bounding box, clipped | 1.96 / 0.57 / 17.9 | 9.1 | 0.62 / 0.48 / 16.3 | 7.6 |
| moments, clipped | 1.31 / 0.57 / 18.4 | 10.6 | 0.63 / 0.48 / 17.3 | 8.0 |

Run time on US states, Europe and 45 European cities was 0.25 to 1.1 s for every shape. On the world, rectangles cost about as much as squares in the centroid layout and up to 1.5 times as much in the packing layout. The machine was shared with other work, so times are indicative.

Summary of the results:

- Per-region ratios keep directions between neighbors better than circles and squares on US states and Europe; in the packing layout by 1.5 to 3.5 degrees. On the world the gain is small or absent.
- A uniform ratio mainly changes the outline of the result. It should follow the outline of the map: on US states, ratio 0.625 gave a displacement of 1.72 against 1.00 for 1.6.
- Adjacency kept does not improve with rectangles; it stays between 0.4 and 0.65 for all shapes.

## Figures

The input is at the left of each result.

US states, packing layout:

![US states, packing layout](us_packing.png)

US states, centroid layout:

![US states, centroid layout](us_centroid.png)

Europe, packing layout (the input includes overseas territories of European countries):

![Europe, packing layout](europe_packing.png)

World countries, packing layout. The last row shows the unclipped bounding box of the whole region:

![World, packing layout](world_packing.png)

Point input (cities with the outline of the countries as boundary), packing layout:

![Cities, packing layout](cities_packing.png)

## What stays difficult

- **Sphere.** Axis-aligned boxes need common axes. Each symbol is drawn north-up in its own projection, so two symbols at high latitude are rotated against each other. A principled solution treats them as oriented boxes in the local frame of each pair and uses a separating-axis test. This was not prototyped. With `projection="auto"`, geographic world data goes to the sphere and therefore raises, as it does for squares today.
- **Restyling.** A square, circle or hexagon styled onto a rectangle layout is inscribed in the rectangle (51 to 71 % of the area with bounding-box ratios on US states). `fit_mode="area"` keeps the area and reaches up to about 40 % of its own area outside the rectangle. The `preset_demers` styling sets `symbol="square"` and would need to leave the symbol unset for rectangles.
- **Point input.** `"geometry"` takes the ratio of the generated cell of each point, which has no meaning for the data. It should raise for point input.
- **Very elongated ratios.** A rule for rejecting or clipping them is needed only for a user column or the whole-region bounding box.
- **Mirror symmetry.** Swapping x and y and using `1/a` mirrors the centroid result to machine precision and the packing result to 0.014 symbol units. A test needs a tolerance.

One related observation, independent of rectangles: the docstring of `topology_gate_distance` states a distance in sums of radii, but the code compares the gap in normalized coordinates, where the whole layout has extent 1, with the default of 2.5. The gate therefore does not close. This was read from the code and not tested separately.

## Proposed pull requests

| PR | Content | Size (without docs) |
| --- | --- | --- |
| 1 | Shared pair geometry for both layouts, circle and square results unchanged; rewrite the two tests that call the private distance helpers | about 100 lines added, 100 removed |
| 2 | Uniform ratio (issue 163): `RectangleSymbol`, `shape="rectangle"`, `aspect` number, axis rule, serialization, tests, documentation, gallery example | about 120 lines of source plus tests |
| 3 | Per-region ratio (issue 164): column, array, `"geometry"`, `LayoutResult.aspects` and `symbol_of`, save and load, point input, preset, documentation | about 120 lines of source plus tests |
| later | Oriented boxes on the sphere | separate issue, not estimated |

The whole prototype without tests and documentation is 263 lines added and 125 removed.

## State of the prototype

- Symbol, layout, square and sphere tests: 742 passed, 2 failed. Both failures call the removed private method `_gap_distance`.
- `mypy` reports 15 errors in the changed files (annotations were not adjusted).
- Checked: serialization and save/load round trips, restyling, `tile_count`, `group_by`, point input, the sphere error.
- Not done: new tests, documentation, changelog, error messages for the new option, the gallery example.

## Decisions

1. API: the shape is set on the layout (`"circle"`, `"square"`, `"rectangle"`, `"ellipse"`) and the ratio is the data argument `aspect` of `create_layout` (a number, a column, an array or a name derived from the geometry), resolved by the caller like `group_by`; layouts declare `supports_aspect`. Ellipses with one ratio for all symbols are included; per-region ellipses are not.
2. Push rule: an option on the centroid and packing layouts with three values (scaled offset along an axis as the default, smaller penetration along an axis, along the line through the centers).
3. Per-region ratio from the geometry: `"geometry"` (bounding box of the largest polygon), `"bbox"` (whole region, clipped to 1/3 to 3) and `"moments"` (clipped to 1/3 to 3).
4. Rectangles raise on the sphere for now; oriented boxes are a separate issue.
5. The geometry-derived values raise for point input.

The pull requests follow the table above, after the point-input change is merged.
