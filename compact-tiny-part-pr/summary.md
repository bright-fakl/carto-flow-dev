---
title: "Compaction: a very small part no longer stops the whole map"
description: A triangle of 1 m2 at a coast blocked every solver step; such rings now get a second crossing test, and a descent that cannot take a step warns
kind: pr
pr: 452
url: https://github.com/bright-fakl/carto-flow/pull/452
issue: 443
topic: infra
project: carto-flow
branch: fix/compact-tiny-part
base: main
date: 2026-12-24
before: a part of 1 m2 that touches land can leave every connected region unchanged, without a warning
after: the regions move as they do without the part
inputs: synthetic squares (plane and sphere), US states, world countries, counties of three states
---

## The call (unchanged)

```python
compacted = compact_coverage(regions, strength=0.8)
```

## Cause

The crossing test asks both ends of a segment to move like a point close to it. The points of the triangle are about
0.2 m from two border segments of about 55 km, so the far ends of these segments were held to 0.2 m per step and no
step was accepted.

## Change

A ring whose extent is below 1 % of the mesh spacing gets a second sufficient condition against crossing: the motion of
the point relative to the nearest point of the segment (r, at distance d) and the turn and stretch of the segment
(e, length L) satisfy `(|r|/d)^2 + (|e|/L)^2 < 0.81`. A warning names the rows when the last descent cannot take a step.

## Figures

Input, main, branch at strength 0.8. Blue dashed: the input outline. The last row is a limitation that remains.

![Input, main and branch](comparison.png)

## Share of the first region that moved

| second part | plane, main | plane, branch | sphere, main | sphere, branch |
|---|---|---|---|---|
| none | 12.6 % | 12.6 % | 12.6 % | 12.6 % |
| 1.4 m | 0.0 % | 13.0 % | 0.3 % | 12.6 % |
| 3 m | 0.0 % | 13.0 % | 0.3 % | 12.6 % |
| 10 m | 0.2 % | 13.0 % | 0.4 % | 12.6 % |
| 100 m | 2.0 % | 12.9 % | 1.9 % | 12.8 % |
| 500 m | | | 12.7 % | 12.6 % |
| 1000 m | 12.9 % | 12.9 % | | |

Sphere: two squares of 10 degrees below one wide region.

## Unaffected inputs

Output geometries compared as WKB between main and the branch: identical for US states (strength 0.3; 0.8; adhesion
-0.7 with coast floor; population targets; sphere; after a flow cartogram), world countries on the sphere, South
America, Africa, Europe, and the counties of Florida, Michigan and Vermont. Synthetic spikes, slots, strips, straits,
holes, notches and small regions of their own (1 m to 10 km) move by the same amounts.

## Alternative not taken

The second test for every pair closer than 1 % of the mesh spacing also fixes the case and changes the thin strips,
but it changes nearly every real map. US states at strength 0.3: 26 of 51 states differ by more than 1 % of their
area; world countries on the sphere: 120 of 177. Whether those results are better or worse was not judged.

## Not covered

- A region that is a very thin strip between others still holds back its neighbors (strip of 100 m: 4 % moved instead
  of about 12 %), without a warning.
- No input was found that still stops without a step; the warning is tested with the second test switched off.
- Seen on main and not changed here: `compact_coverage(load_us_states(), 0.3)` returns an empty geometry for
  Tennessee (with the area warning).

`figures.py` in this folder makes the figure.
