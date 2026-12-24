"""Spacing of the points added on reading: crossings, errors, time"""
import sys; from export_points import *
sys.argv=["x"]; src=open("points_on_reading.py").read(); exec(src[:src.index("W=load_world()")])
W=load_world(); w=W[(W.pop_est>0)&(W.continent!="Seven seas (open ocean)")&(W.gdp_md_est>0)].reset_index(drop=True)
km=lambda d:d*np.degrees(1/6371.007)
sm=lambda g,d:g.assign(geometry=shapely.coverage_simplify(np.asarray(g.geometry),d)) if d else g
for lab in ("Africa","South America","Europe"):
    for d in (0,1.):
        g=sm(w[w.continent==lab].reset_index(drop=True),d)
        if lab=="Europe": g=g[~g.name.isin(["Russia","France"])].reset_index(drop=True)
        crs=resolve_projection(g,"auto").crs
        for s in (None,111,50,25):
            x=g.to_crs(crs) if s is None else gpd.GeoDataFrame(g.drop(columns="geometry"),geometry=gpd.GeoSeries(path(g,km(s)),crs=4326).to_crs(crs).values,crs=crs); o=[]
            for val in ("pop_est","gdp_md_est"):
                for rep in ((False,True) if s is None else (False,)):
                    f=create_flow_cartogram(x,val,projection=None,options=MorphOptions(show_progress=False,**({"validity":"repair-crossings"} if rep else {}))); y=f.to_geodataframe(); e=f.get_errors(); n,cr,inv=chk(y,crs); o.append("%s%s %s %.1f/%.1f%% crossings %d invalid %d"%(val[:3]," repair" if rep else "",f.status,e.mean_error_pct,e.max_error_pct,cr,inv))
            print(lab,"simplified %g"%d,"spacing",s,"coordinates",len(shapely.get_coordinates(x.geometry)),"|"," | ".join(o),flush=True)
for s in (None,111,50,25):
    for col in ("gdp_md_est","pop_est"):
        for G in (256,512):
            m=read(w,True)
            if s: q,Y=every(m,m.points,s/6371.); q.points=Y; m=q
            for _ in range(2): t=time.perf_counter(); mm,X,i=flow(m,w[col].to_numpy(float),sphere_grid(G),options=MorphOptions(show_progress=False)); t=time.perf_counter()-t
            c=crossing_pairs(mm,X); print("globe",col[:3],G,"spacing",s,"points",len(X),"%.2fs"%t,i["status"],"%.2f"%i["err"].mean_error_pct,"crossings",len(c),"regions crossing",len(regions(mm,c)),flush=True)
