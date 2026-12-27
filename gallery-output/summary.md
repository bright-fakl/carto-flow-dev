---
title: "Gallery pages show only what the examples print"
date: 2026-12-27
kind: pr
project: carto-flow
pr: 515
url: https://github.com/bright-fakl/carto-flow/pull/515
---

**Cause.** The gallery build copies everything an example writes into its page. Examples that did not pass `show_progress=False` showed the flow and packing progress bars, and warnings from carto-flow, matplotlib and geopandas were copied too. The values of last expressions were also shown.

**Fix.** A docs build hook turns off the progress bars and filters the warnings, and the gallery no longer captures expression values. One place covers existing and future examples.

**Checked.** A build of the seven affected examples: the only output left is what `plot_election_area_bias` prints.

**Trade-off.** Warnings that say something about an example's result, such as invalid geometries in the COVID waves example, are no longer shown on the page.
