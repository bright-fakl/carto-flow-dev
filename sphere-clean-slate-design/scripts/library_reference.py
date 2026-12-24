"""Run the library and report time, errors and crossings."""
import time, shapely
from model import *; from overlap_measures import crossing_pairs, overlap
from carto_flow import create_flow_cartogram, MorphOptions
from carto_flow.data import *
def lib(lab,g,val,sph,G,rep=2,**k):
    o=MorphOptions(show_progress=False,**({} if G is None else {"grid":G}),**k)
    for _ in range(rep): t=time.perf_counter(); r=create_flow_cartogram(g,val,projection="sphere" if sph else None,options=o); t=time.perf_counter()-t
    y=r.to_geodataframe(); m=read(y,sph); e=r.get_errors(); st=""
    if sph:   # the state of the library with its own points: great-circle edges between them
        import geopandas as gpd; from carto_flow.geo_utils.plane import plane_to_lonlat
        z=gpd.GeoSeries([shapely.transform(q,plane_to_lonlat) for q in r.snapshots.last().geometry] if r.status!="x" else [],crs=4326); q=read(z.to_frame("geometry"),True); st="own points %d crossings %d"%(len(q.points),len(crossing_pairs(q,q.points)))
    print("library",lab,G,k,"%.2fs"%t,r.status,r.niterations if hasattr(r,"niterations") else "","mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),"points",len(m.points),st,"crossings",len(crossing_pairs(m,m.points)),"overlap %.5f%%"%overlap(m,m.points),flush=True); return r
