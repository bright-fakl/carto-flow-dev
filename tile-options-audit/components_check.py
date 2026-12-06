import warnings, numpy as np
from carto_flow import data
from carto_flow.symbol_cartogram import create_symbol_cartogram
from carto_flow.symbol_cartogram.layouts.tiles import TileLayout
w=data.load_world(); g=w[w.continent=="Asia"].to_crs("EPSG:6933").reset_index(drop=True)
g["n"]=np.maximum(1,(g["pop_est"]/g["pop_est"].sum()*120).round()).astype(int)
def run(comp, **kw):
    with warnings.catch_warnings(record=True) as ws:
        warnings.simplefilter("always")
        r=create_symbol_cartogram(g,"pop_est",layout=TileLayout(components=comp),show_progress=False,**kw)
    gd=r.to_geodataframe()
    pos=np.c_[gd["_symbol_x"].round(0),gd["_symbol_y"].round(0)]
    oi=np.asarray(r.symbols["original_index"]) if "original_index" in r.symbols.columns else np.arange(len(gd))
    return pos,[str(x.message)[:55] for x in ws if "components" in str(x.message)]
for label,kw in [("single",{}),("tile_count",{"tile_count":"n"})]:
    base,_=run("separate",**kw)
    for c in ["connected","spaced"]:
        p,msg=run(c,**kw)
        same=np.array_equal(np.sort(base.view([('',base.dtype)]*2),axis=0),np.sort(p.view([('',p.dtype)]*2),axis=0)) if base.shape==p.shape else False
        print(label,c,"identical tile set to separate:",same,"| warning:",msg)
