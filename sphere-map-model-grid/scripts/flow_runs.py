import warnings; warnings.filterwarnings("ignore")
import sys, time, numpy as np, shapely
from gridflow import *; from overlap_measures import crossing_pairs, overlap
from carto_flow import create_flow_cartogram
from carto_flow.data import *
def show(lab,m,X,i,t,p=None): e=i["err"]; print(lab,"%.2fs"%t,i["status"],i["n"],"mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),"points",len(X),"added",i["added"],"crossings",len(crossing_pairs(m,X)),"overlap %.5f%%"%overlap(m,X),{k:round(x,2) for k,x in (p or {}).items()},flush=True)
def grids(o,gdf,sph,G): return sphere_grid(G) if sph else lib_grid(gdf,G)
def lib_grid(gdf,G):
    from carto_flow.flow_cartogram.grid import Grid, GridSpec
    sp=GridSpec(G) if isinstance(G,int) else G; return Grid.from_bounds(gdf.total_bounds,size=sp.size,margin=sp.margin,square=sp.square)
def lib(lab,g,val,sph,G,rep=2,**k):
    o=MorphOptions(show_progress=False,**({} if G is None else {"grid":G}),**k)
    for _ in range(rep): t=time.perf_counter(); r=create_flow_cartogram(g,val,projection="sphere" if sph else None,options=o); t=time.perf_counter()-t
    y=r.to_geodataframe(); m=read(y,sph); e=r.get_errors(); st=""
    if sph:   # the state of the library with its own points: great-circle edges between them
        import geopandas as gpd; from carto_flow.geo_utils.plane import plane_to_lonlat
        z=gpd.GeoSeries([shapely.transform(q,plane_to_lonlat) for q in r.snapshots.last().geometry] if r.status!="x" else [],crs=4326); q=read(z.to_frame("geometry"),True); st="own points %d crossings %d"%(len(q.points),len(crossing_pairs(q,q.points)))
    print("library",lab,G,k,"%.2fs"%t,r.status,r.niterations if hasattr(r,"niterations") else "","mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),"points",len(m.points),st,"crossings",len(crossing_pairs(m,m.points)),"overlap %.5f%%"%overlap(m,m.points),flush=True); return r
if __name__=="__main__":
    s=load_us_census(population=True); W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
    for lab,g,val,sph,Gs in (("states",s,"Population",False,(256,)),("states",s,"Population",True,(1024,)),("world-2",w,"pop_est",True,(256,512)),("world",W,"pop_est",True,(256,512))):
        for G in Gs:
            m=read(g,sph); v=g[val].to_numpy(float); gr=grids(None,g,sph,G)
            for rep in (False,True):
                for _ in range(2): p={}; t=time.perf_counter(); m=read(g,sph); mm,X,i=flow(m,v,gr,repair=rep,prof=p); t=time.perf_counter()-t
                show("model %s %s %s"%(lab,G,"repair" if rep else ""),mm,X,i,t,p)
            lib(lab,g,val,sph,G)
