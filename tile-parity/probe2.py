import warnings, numpy as np, geopandas as gpd
from shapely.geometry import box
from carto_flow.symbol_cartogram import create_symbol_cartogram, TileLayout, MosaicLayout, GridBasedLayout
from carto_flow.data import load_us_census
warnings.simplefilter('ignore')
L = dict(grid=GridBasedLayout, mosaic=MosaicLayout, tiles=TileLayout)
sq = [box(i, j, i+1, j+1) for j in range(4) for i in range(4)]
def g(**c): return gpd.GeoDataFrame(c, geometry=sq)
for name, v, kw in [('size 1..16', np.arange(1, 17), {}), ('size with zeros', [0]*3 + list(range(1, 14)), {}), ('size all zero', [0]*16, {}),
                    ('size norm total', np.arange(1, 17), dict(size_normalization='total')), ('pre_scale', np.arange(1,17), dict(pre_scale=True))]:
    for k, c in L.items():
        try:
            r = create_symbol_cartogram(g(v=v), 'v', layout=c(), show_progress=False, **kw); lr = r.layout_result
            s = np.array([t.scale for t in lr.transforms])
            gd = r.to_geodataframe()
            a = gd.area
            ov = sum(x.intersection(y).area for i, x in enumerate(gd.geometry) for y in list(gd.geometry)[i+1:])
            print(f'{name:16s} {k:7s} scale {s.min():.2f}..{s.max():.2f} symbol area {a.min():.2f}..{a.max():.2f} total {a.sum():.1f} tile {lr.tiling_result.tile_size:.2f} overlap {ov:.3f}')
        except Exception as e:
            print(f'{name:16s} {k:7s} {type(e).__name__}: {str(e)[:80]}')
st = load_us_census(population=True, contiguous_only=True)
for k, c in L.items():
    lr = create_symbol_cartogram(st, 'Population', layout=c(), show_progress=False).layout_result
    gd = create_symbol_cartogram(st, 'Population', layout=c(), show_progress=False).to_geodataframe()
    print('states by population', k, 'tile size', round(lr.tiling_result.tile_size), 'total symbol area / land', round(gd.area.sum() / st.area.sum(), 2))
# adjacency override
adj = np.zeros((16, 16)); adj[0, 15] = adj[15, 0] = 1
for k, c in L.items():
    a = create_symbol_cartogram(g(), layout=c(), show_progress=False).layout_result
    b = create_symbol_cartogram(g(), layout=c(), adjacency=adj, show_progress=False).layout_result
    pa = [t.position for t in a.transforms]; pb = [t.position for t in b.transforms]
    print('user adjacency changes layout:', k, not np.allclose(pa, pb))
# saved results and show_pool
for k, c in L.items():
    r = create_symbol_cartogram(g(), layout=c(), show_progress=False)
    d = r.layout_result.serialize()
    from carto_flow.symbol_cartogram.layouts import LayoutResult
    back = LayoutResult.deserialize(d)
    print(k, type(back).__name__, 'tiling_result after load', getattr(back, 'tiling_result', None) is not None, 'tiles_gdf', getattr(back, 'tiles_gdf', None) is not None)
