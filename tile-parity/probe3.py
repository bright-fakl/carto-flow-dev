import warnings, tempfile, os, numpy as np, geopandas as gpd
from shapely.geometry import box
from carto_flow.symbol_cartogram import create_symbol_cartogram, TileLayout, MosaicLayout, GridBasedLayout, SymbolCartogram
warnings.simplefilter('ignore')
g = gpd.GeoDataFrame(geometry=[box(i, j, i+1, j+1) for j in range(4) for i in range(4)])
for k, c in dict(grid=GridBasedLayout, mosaic=MosaicLayout, tiles=TileLayout).items():
    r = create_symbol_cartogram(g, layout=c(), show_progress=False)
    p = os.path.join(tempfile.mkdtemp(), 'x.json')
    r.save(p); b = SymbolCartogram.load(p); lr = b.layout_result
    print(k, type(lr).__name__, 'tiling_result', getattr(lr, 'tiling_result', None) is not None, 'tiles_gdf', getattr(lr, 'tiles_gdf', None) is not None)
