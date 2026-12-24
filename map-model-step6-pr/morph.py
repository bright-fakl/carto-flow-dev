import pickle, sys, warnings
import numpy as np, shapely
sys.path.insert(0, ".")
from run import us
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram
from carto_flow.symbol_cartogram.layouts.tiles import _on_sphere as T

out = {}
o = T.morph_pieces
def cap(pieces, capacity, *a, **k):
    shapes, ok = o(pieces, capacity, *a, **k)
    if isinstance(shapes[0], shapely.Geometry):
        from carto_flow.geo_utils.plane import plane_to_lonlat
        ll = [shapely.make_valid(shapely.transform(g, plane_to_lonlat)) for g in shapes]
        area = np.array([g.area for g in shapes])
    else:
        from carto_flow.symbol_cartogram.layouts.tiles._premorph import _lonlat_polygon
        ll = [_lonlat_polygon(g) for g in shapes]
        area = np.array([g.area for g in shapes])
    out.update(wkb=shapely.to_wkb(ll), area=area, capacity=np.asarray(capacity), morphed=ok)
    return shapes, ok
T.morph_pieces = cap
warnings.simplefilter("always")
with warnings.catch_warnings(record=True) as w:
    create_symbol_cartogram(us(), projection="sphere", layout=TileLayout(pre_morph=True, tile_scale=2.0), show_progress=False)
    out["warnings"] = [str(x.message)[:160] for x in w if "morph" in str(x.message).lower()]
pickle.dump(out, open(sys.argv[1], "wb"))
