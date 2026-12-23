import warnings; warnings.filterwarnings("ignore")
import time
from repair_runs import *; from carto_flow import create_flow_cartogram, MorphOptions
D=data()
def lib(lab,g,val,sph,crs=None,**k):
    x=g if crs is None else g.to_crs(crs); s2=sph and crs is None; dens=lambda y:shapely.get_num_coordinates(y.geometry).sum()
    for r in range(2):
        t=time.perf_counter(); o=create_flow_cartogram(x,val,projection="sphere" if s2 else None,options=MorphOptions(show_progress=False,**k)); t=time.perf_counter()-t
    y=o.to_geodataframe(); m=read(y,s2); e=o.get_errors(); print("library",lab,crs or "",k,"%.2fs"%t,o.status,"mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),"ring points",dens(x),"->",dens(y),"crossings %d regions %d overlap %.5f%%"%summary(m,m.points),"invalid",len(o.invalid_regions),flush=True)
for lab,(g,val,sph) in D.items():
    if not sph:
        for k in ({},dict(validity="repair-crossings"),dict(validity="repair-quadtree"),dict(component_scaling="prescale",validity="repair-crossings")): lib(lab,g,val,sph,**k)
    else:
        for k in ({},dict(component_scaling="flow"),dict(component_scaling="prescale")): lib(lab,g,val,sph,**k)
        for k in ({},dict(validity="repair-crossings"),dict(component_scaling="flow",validity="repair-crossings")): lib(lab,g,val,sph,"EPSG:8857",**k)
