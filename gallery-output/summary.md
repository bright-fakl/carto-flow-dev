---
title: "Gallery examples print no progress bars or stray values"
date: 2026-12-27
kind: pr
project: carto-flow
pr: 515
url: https://github.com/bright-fakl/carto-flow/pull/515
---

**Cause.** The gallery build copies everything an example writes into its page. Some calls did not pass `show_progress=False`, two examples ended a cell on a call that returns a value, and `plt.show()` adds a warning in local builds.

**Fix.** In the examples: progress bars are turned off in the calls, returned values are assigned to `_`, and `plt.show()` is removed.

**Checked.** A build of all 41 examples shows no progress bars or values.

**Still shown.** Library warnings on the globe animation page (projection, grid resolution, invalid geometries), and a shapely deprecation warning from geopandas on the dot density page.
