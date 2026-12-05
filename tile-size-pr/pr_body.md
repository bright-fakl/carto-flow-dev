Stacked on #216 (base `feat/tiles-adjacency`).

## Change

- `TileLayout` gains `tile_size`: the size of the lattice tiles, as `TileMetrics.tile_size` reports it. None (default) keeps the previous size. The grid and mosaic layouts are to be replaced by `tiles`, and mosaic has this option.
- A size that is not a positive finite number, or that gives a lattice of more than 200,000 tiles, raises `ValueError`.
- `TileMetrics` gains `n_holes`, the unused tiles that used tiles enclose, and `n_land_holes`, those more than half over the input.
- Layouts without `tile_size` are unaffected.

## Effect of other sizes

On seven inputs at 0.8 to 1.25 times the default size: exact tile counts and no split land mass or group in all runs. Smaller tiles contract the layout inside the map outline, larger ones extend beyond it. US House seats at 0.8 keep 73 of 107 neighbor pairs touching, against 87 at the default.

## Checks

`make check` clean; 2186 tests passed, 2 skipped, 4 xfailed; mypy clean on Python 3.10. Docs build not run.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
