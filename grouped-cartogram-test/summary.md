---
title: "Grouped cartograms and subdivision"
description: The two functions on counties in states, with every group cartogram, both fills and three levels.
kind: pr
pr: 333
url: https://github.com/bright-fakl/carto-flow/pull/333
topic: nested cartograms
project: carto-flow
branch: feat/grouped-cartogram
base: main
date: 2026-12-18
before: "`create_nested_cartogram` runs a list of steps."
after: "`create_grouped_cartogram` moves members along with any of four group cartograms; `subdivide` fills the shapes."
inputs: The 217 counties of the nine Northeast states by population, in an equal-area projection, with two user points. The middle level of the three-level case is two census divisions.
---

![Maps of the Northeast: the input; counties moved with flow, Voronoi, symbol and non-contiguous state cartograms; the states filled with Voronoi cells and with a treemap split; and three levels.](maps.png)

Implementation of the [proposal](https://bright-fakl.github.io/carto-flow-dev/grouped-cartogram-proposal/). The plan works for all four group cartograms, both fills, three levels and input in geographic coordinates.

| Group cartogram | Voronoi fill, largest area error | Treemap fill, largest area error |
|---|---|---|
| Flow | 0.6 % | 0.0 % |
| Voronoi | 0.4 % | 0.0 % |
| Symbol (circles) | 0.5 % | 0.0 % |
| Non-contiguous | 1.9 % | 11.6 % |

The errors are of each county's share of its state.

## Code

Representative cases of the figure. The blocks share the data prepared at the top, and need the branch of pull request 333.

```python
import geopandas as gpd
from carto_flow import create_grouped_cartogram, subdivide
from carto_flow.data import load_us_census
from carto_flow.geo_utils import densify_coverage

counties = load_us_census(level="county", population=True)
counties = counties[counties.Region == "Northeast"].reset_index(drop=True).to_crs(5070)
counties = densify_coverage(counties, max_segment_length=5_000)
points = counties.loc[[counties.Population.idxmax(), counties.area.idxmax()]].representative_point()
cities = {"cities": gpd.GeoDataFrame(geometry=points.values, crs=counties.crs)}

# states as a flow cartogram, counties and cities moved along
result = create_grouped_cartogram("flow", counties, by="State Name", size="Population", landmarks=cities)
result.groups, result.members, result.landmarks

# circle states, filled with Voronoi counties
result = create_grouped_cartogram("symbol", counties, by="State Name", size="Population", landmarks=cities)
filled, moved = subdivide(result.groups, result.members, by="State Name", size="Population",
                          landmarks=result.landmarks)

# Voronoi states, split into counties as a treemap
result = create_grouped_cartogram("voronoi", counties, by="State Name", size="Population")
filled, _ = subdivide(result.groups, result.members, by="State Name", size="Population",
                      method="proportional")

# three levels: divisions, states, counties
middle = counties["State Name"].isin(["New York", "New Jersey", "Pennsylvania"])
counties["Division"] = middle.map({True: "Middle Atlantic", False: "New England"})
result = create_grouped_cartogram("voronoi", counties, by=["Division", "State Name"], size="Population")
states, moved_counties = subdivide(result.groups, result.levels["State Name"], by="Division",
                                   size="Population", landmarks={"counties": result.members})
filled, _ = subdivide(states, moved_counties["counties"], by="State Name", size="Population")
```

## Found while testing

- **The landmark mesh guard is required.** Without it, moving the user's points after a Voronoi fill used more than 5 GB of memory. The branch takes the guard from pull request 331. The guard falls back to another placement without a warning.
- **A Voronoi fill does not keep counties where they were.** The moved counties only give the starting positions, and the relaxation moves them. A user's point stays with its county, so it can move far inside the state (the star in New York).
- **The treemap fill ignores positions by default.** It splits in the order of the rows; see `by_position` below.
- **The non-contiguous case is less exact.** The shapes keep all their islands, and both fills miss more there (up to 2.8 % of a shape uncovered or outside).
- **The cartogram object is edited.** Its landmarks are replaced by the user's sets.

## Rebased on main

The branch is rebased on main with the split changes and the named landmarks: `landmarks` is a dict of named GeoDataFrames in both functions, the non-contiguous cartogram and `explode_geodataframe`. The errors in the table are unchanged. The figure was made before the rebase.

Pull request 331 is superseded by this one; its landmark mesh guard is included.

## Arranging the children by position

`subdivide(..., method="proportional", by_position=True)` passes a point inside each child to `split`. It is off by
default. A county's color says where it is in its state.

![Three rows: the input counties, the fill in row order and the fill by position, for a treemap in the input states, a treemap in flow cartogram states, and a radial treemap in the input states.](by_position.png)

| Fill | Order | Neighbor pairs kept | Median compactness | Largest area error |
|---|---|---|---|---|
| Input states, treemap | rows | 19 % | 0.58 | 0.0 % |
| Input states, treemap | position | 56 % | 0.69 | 0.0 % |
| Flow states, treemap | rows | 18 % | 0.59 | 0.0 % |
| Flow states, treemap | position | 53 % | 0.69 | 0.0 % |
| Input states, radial treemap | rows | 22 % | 0.25 | 0.0 % |
| Input states, radial treemap | position | 50 % | 0.22 | 0.0 % |

Neighbor pairs kept: of the pairs of counties of one state that are within 100 m of each other in the input, the share
that still are. Compactness is 4π area / perimeter². With many children the radial treemap makes thin rings either way.

```python
filled, _ = subdivide(result.groups, result.members, by="State Name", size="Population",
                      method="proportional", by_position=True)
```

## Ready for review

The pull request replaces `create_nested_cartogram` (not released) and adds a how-to, a gallery example, reference pages
and the changelog entry.

On the sphere only the flow method works, because the members move along as landmarks
([issue 324](https://github.com/bright-fakl/carto-flow/issues/324) for symbol and Voronoi; non-contiguous cartograms do
not support them there either). An equal-area `projection=` avoids the sphere. Testing on world countries also found two
failures that happen on main too: the Voronoi cartogram of the dissolved continents raises `AttributeError`, and the
non-contiguous cartogram can return a shape with a degenerate ring that `split` cannot cut.
