import sys, time, pickle, warnings, numpy as np, shapely
warnings.simplefilter("ignore")
import carto_flow.data as cd
from carto_flow.voronoi_cartogram import create_voronoi_cartogram, sphere as VS
us=cd.load_us_states().to_crs(4326); w=cd.load_world().to_crs(4326)
conus=us[~us.name.isin(["Alaska","Hawaii"])]
out={}
for name,f in [("us",us),("conus",conus),("world",w)]:
    read=VS._as_read(f)
    vs={"input":f,"same1":read.set_geometry(shapely.segmentize(read.geometry.values,1.0)),"same01":read.set_geometry(shapely.segmentize(read.geometry.values,0.1))}
    for k,v in vs.items():
        ts=[]
        for rep in range(3 if k=="input" else 1):
            t=time.perf_counter(); r=create_voronoi_cartogram(v,projection="sphere"); ts.append(time.perf_counter()-t)
        out[name,k]=dict(cells=list(r.cells),pos=r.positions,err=r.metrics["mean_area_error_pct"],t=min(ts))
    out[name,"regions"]=list(read.geometry)
    if hasattr(VS,"_central_points_inside"):
        start=lambda g: VS._central_points_inside(np.asarray(g,dtype=object))
    else:
        start=lambda g: np.array([VS._central_point(np.asarray(g,dtype=object)[i:i+1]) for i in range(len(g))])
    for k,v in vs.items():
        out[name,k]["start"]=start(VS._as_read(v).geometry.values)
pickle.dump(out,open(sys.argv[1],"wb"))
