---
title: "Map model, step 8: a border lost next to a junction"
description: The compaction keeps a shared border shared where a second junction lies next to one of its ends
kind: pr
pr: 463
url: https://github.com/bright-fakl/carto-flow/pull/463
topic: infra
project: carto-flow
branch: fix/compaction-junction-border
base: main
date: 2026-12-24
related: map-model-plan, map-model-step8-coast-share-pr
before: a junction a few meters from the end of a border made it coast on both sides
after: the border stays shared
inputs: countries of Africa, Europe and Asia in an equal-area projection
---

## What was wrong

A shared border between two countries could be taken for coastline.

Compaction keeps a **shared border** attached to both neighbors, while **coast** is free to move and change shape. An
edge counts as shared only if both neighbors have the same two end points. Neighbors in real data do not always list the
same points, so compaction first adds to an edge any point of another region that lies on it (within a few meters).

An outline is a list of points; a point here is any of them, whether the outline bends sharply there or not. The failure
needs two points a few meters apart, J and K. A, B and C meet at J. A and B share the long edge X-J. K is a point on the
border of A and C only: it lies just before J on the way from X, slightly off the line toward A.

![](example.png)

- A already has K in its outline, so nothing is added to A.
- B does not have K. K is close enough to X-J to count as lying on it, so it is added to B.
- A now has the edge X-J, and B has X-K and K-J. K-J still matches A, but X-J and X-K do not match each other.
- **The long edge counts as coast for both countries.** The error is meters in size; the edge it spoils can be very long.

This happened between Burundi and Rwanda, and between Belgium and the Netherlands.

## The fix

A point is not added to an edge if either neighbor on that edge already has it in its outline. A and B keep the same edge
X-J.

## Why results change this much

Countries that had come loose from each other are attached again. At full strength the shape of a continent depends on
which countries are attached, so a few restored borders change much of Europe. With default parameters the change is
moderate in Europe and almost none in Africa. The bundled US states are affected too: three borders were counted as
coast. At strength 0.3 the states differ from before by 6 % of their area (median), District of Columbia by much more.

## How general the fix is

It covers this failure: the tidy-up parting the two sides of a shared edge. Checked by counting shared edges that are no
longer shared after the tidy-up:

| input | before the fix | after |
|---|---|---|
| 500 generated maps with this pattern, without gaps or overlaps | all 500 lose an edge | none |
| countries of the world, equal-area projection | 2 edges | none |
| US states | 3 edges | none |

It is not a proof for every input, and it does not change how points are joined by grid cell (issue 460).

## Default parameters

Input, before and after, with the input outline in black.

![Default parameters](default.png)

## Strength 1, coast weight 0, coast floor 1

![Strength 1](floor.png)

## Europe, continental part

![Europe enlarged](europe_zoom.png)

## US states

Contiguous states, default parameters apart from the strength; main at bdd38b9 (with the two needles of the current
data), without and with the fix. Red in the left panels: the three borders that were counted as coast. They are short on
the map (two needles and one at the District of Columbia).

![US states](us_states.png)

Median difference per state: 6 % of its area at strength 0.3, 29 % at strength 1. The District of Columbia is smaller
than the distance it moves, so before and after do not overlap. The script is `make_us_figure.py`.

## Measures

Difference in shape per country, share of its area.

| Case | median | largest |
|---|---|---|
| Africa, default | 0.3 % | 7 % (Uganda) |
| Europe, default | 5 % | 21 % (Luxembourg) |
| Africa, strength 1 | 13 % | 200 % (Rwanda, moved) |
| Europe, strength 1 | 46 % | 183 % (Luxembourg) |
| Asia, strength 1 | 7 % | 100 % (Kuwait) |

At strength 1 the result depends strongly on the neighbor relations. In Europe, Russia now ends round (compactness
0.97, before 0.59), also without a coast floor.
