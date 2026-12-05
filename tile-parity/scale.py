import warnings, time, sys, resource
import numpy as np
from carto_flow.symbol_cartogram import create_symbol_cartogram, TileLayout, MosaicLayout, GridBasedLayout
from carto_flow.data import load_us_census
warnings.simplefilter('ignore')
key, kind, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
L = dict(grid=GridBasedLayout, mosaic=MosaicLayout, tiles=TileLayout)
if kind == 'plain':
    g = load_us_census(level='county', population=True, contiguous_only=True, simplify=1000).to_crs('ESRI:102003')
    g['c'] = g.geometry.centroid.x
    g = g.sort_values('c').iloc[:n].reset_index(drop=True); kw = {}
else:
    g = load_us_census(population=True, contiguous_only=True).reset_index(drop=True)
    p = g['Population'] / g['Population'].sum() * n
    g['n'] = np.maximum(np.round(p), 1).astype(int); kw = dict(tile_count='n')
t = time.perf_counter()
try:
    lr = create_symbol_cartogram(g, layout=L[key](), show_progress=False, **kw).layout_result
    extra = ''
    if key != 'grid':
        m = lr.metrics.algorithm; extra = f'split {getattr(m, "n_split_groups", None) if key == "mosaic" else m.n_split_groups} noncontig {getattr(m, "n_noncontiguous_regions", "-")} correct {m.regions_correct}/{m.regions_total}'
    print(key, kind, n, 'tiles', len(lr.transforms), f'{time.perf_counter()-t:.1f}s peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.1f} GB', extra, flush=True)
except BaseException as e:
    print(key, kind, n, type(e).__name__, str(e)[:100], f'{time.perf_counter()-t:.1f}s', flush=True)
