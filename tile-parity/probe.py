import warnings, time, sys
import numpy as np, geopandas as gpd
from shapely.geometry import box, Point, MultiPolygon
from carto_flow.symbol_cartogram import create_symbol_cartogram, TileLayout, MosaicLayout, GridBasedLayout
from carto_flow.data import load_us_census
L = dict(grid=GridBasedLayout, mosaic=MosaicLayout, tiles=TileLayout)
sq = [box(i, j, i+1, j+1) for j in range(4) for i in range(4)]
def g(geoms=sq, **c): return gpd.GeoDataFrame(c, geometry=geoms)
cases = {
 'plain': (g(), {}, {}),
 'size column': (g(v=np.arange(1, 17)), dict(size_column='v'), {}),
 'size zeros': (g(v=[0]*3 + list(range(1, 14))), dict(size_column='v'), {}),
 'size all zero': (g(v=[0]*16), dict(size_column='v'), {}),
 'tile_count': (g(n=[2]*16), dict(tile_count='n'), {}),
 'tile_count with 0': (g(n=[0, 3] + [1]*14), dict(tile_count='n'), {}),
 'tile_count all 0': (g(n=[0]*16), dict(tile_count='n'), {}),
 'group_by': (g(k=[i // 8 for i in range(16)]), dict(group_by='k'), {}),
 'one region': (g(sq[:1]), {}, {}),
 'two far': (g([box(0,0,1,1), box(100,0,101,1)]), {}, {}),
 'tiny island': (g(sq + [box(9, 9, 9.02, 9.02)]), {}, {}),
 'points': (g([Point(i % 4, i // 4) for i in range(16)]), {}, {}),
 'empty geometry': (g(sq[:15] + [box(0,0,0,0).buffer(0)]), {}, {}),
 'overlapping': (g([box(0,0,2,2)] * 5 + sq), {}, {}),
 'square': (g(), {}, dict(tiling='square')),
 'triangle': (g(), {}, dict(tiling='triangle')),
 'quadrilateral': (g(), {}, dict(tiling='quadrilateral')),
 'rotation': (g(), {}, dict(rotation=20.0, offset=(0.3, 0.2))),
}
warnings.simplefilter('ignore')
for name, (data, kw, opts) in cases.items():
    out = []
    for key, cls in L.items():
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            try:
                r = create_symbol_cartogram(data, layout=cls(**opts), show_progress=False, **kw)
                lr = r.layout_result
                note = f'ok {len(lr.transforms)}'
            except Exception as e:
                note = f'{type(e).__name__}: {str(e)[:70]}'
        u = [str(x.message)[:60] for x in w if x.category is UserWarning]
        out.append(f'{key}: {note}' + (f' [warn {u[0]}]' if u else ''))
    print(f'== {name}\n   ' + '\n   '.join(out), flush=True)
