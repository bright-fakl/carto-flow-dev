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

A point of one region on an edge of another is inserted into that edge. Where two junctions are a few meters apart, the
second one was inserted into one side of a shared border only. The border was then coast on both sides: Burundi and
Rwanda, Belgium and the Netherlands.

## Default parameters

Input, before and after, with the input outline in black.

![Default parameters](default.png)

## Strength 1, coast weight 0, coast floor 1

![Strength 1](floor.png)

## Europe, continental part

![Europe enlarged](europe_zoom.png)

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
