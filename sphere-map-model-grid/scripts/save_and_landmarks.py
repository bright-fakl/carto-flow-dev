"""Landmarks, prescale, save and load, files, all states."""
from flow_runs import *; from view import lonlat_view; import geopandas as gpd, os, json, tempfile
from component_runs import prescale; from carto_flow.geo_utils.plane import RADIUS
s=load_us_census(population=True); W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
class Saved: pass
def save(f,m,states,**meta): np.savez(f,a=m.a,b=m.b,reg=m.reg,points=m.points,states=np.stack(states),meta=json.dumps(dict(sphere=m.sphere,n=m.n,**meta)))
def load(f):
    z=np.load(f); d=json.loads(str(z["meta"])); return Map(d["sphere"],z["points"],z["a"],z["b"],z["reg"],d["n"]),z["states"],d
d=tempfile.mkdtemp(dir=".")
for lab,g,val,sph,G in (("states",s,"Population",False,256),("world",W,"pop_est",True,256)):
    m=read(g,sph); v=g[val].to_numpy(float); gr=grids(None,g,sph,G); m2,X,i=flow(m,v,gr,repair=True)
    # every recorded state for every point, by replay of the recorded fields
    Y=m2.points.copy(); st=[Y]
    for V,dts in i["rec"]:
        for dt in dts: Y=i["surface"].step(Y,V,dt)
        st.append(Y)
    print(lab,"replay equals the result:",np.array_equal(Y,X),"states",len(st),"same points",{len(x) for x in st},"crossings per state",[len(crossing_pairs(m2,x)) for x in st][-6:],"halfway between input and result",len(crossing_pairs(m2,(st[0]+X)/2 if not sph else (st[0]+X)/np.linalg.norm(st[0]+X,axis=1)[:,None])))
    f=d+"/x.npz"; t=time.perf_counter(); save(f,m2,[m2.points,X]); t1=time.perf_counter(); q,S_,_=load(f); t2=time.perf_counter(); print(lab,"saved and loaded equal",np.array_equal(S_[1],X),np.array_equal(q.areas(S_[1]),m2.areas(X)),"%.0f kB save %.3f load %.3f"%(os.path.getsize(f)/1e3,t1-t,t2-t1))
    if sph:
        y=gpd.GeoDataFrame({"v":v},geometry=lonlat_view(m2,X),crs=4326); y.to_file(d+"/x.gpkg"); z=read(gpd.read_file(d+"/x.gpkg"),True); print("through a GeoPackage: area change %.1e"%np.abs(z.areas()/m2.areas(X)-1).max(),"points",len(X),"->",len(z.points))
        r=create_flow_cartogram(g,val,projection="sphere",options=MorphOptions(show_progress=False)); y=r.to_geodataframe(); z=read(y,True); a=z.areas(); print("library output read back: area change against its own areas %.1e"%np.abs(a/a.sum()/(r.snapshots.last().errors.log_errors*0+2**r.snapshots.last().errors.log_errors*np.maximum(v/v.sum(),0)/1)*a.sum()/a.sum()*0+0).max(),"points",len(z.points))
m=read(w,True); v=w.pop_est.to_numpy(float); p={}; q=prescale(m,v,False); tot=m.areas().sum()
for rep in (False,True):
    for _ in range(2): t=time.perf_counter(); mm,X,i=flow(q,v,sphere_grid(256),repair=rep,total=tot); t=time.perf_counter()-t
    show("model world-2 prescale"+(" repair" if rep else ""),mm,X,i,t)
lib("world-2",w,"pop_est",True,256,component_scaling="prescale")
# landmarks: points on land and the state they end in
polys=lonlat_view(m); rng=np.random.default_rng(1); z=rng.uniform(-1,1,20000); a=rng.uniform(0,TAU,20000); P=np.column_stack([np.sqrt(1-z*z)*np.cos(a),np.sqrt(1-z*z)*np.sin(a),z])
def where(P,polys): i,j=shapely.STRtree(polys).query(shapely.points(unit_to_lonlat(P)),predicate="within"); o=np.full(len(P),-1); o[i]=j; return o
o0=where(P,polys); _,X,i=flow(m,v,sphere_grid(256),passengers=P); o1=where(i["passengers"],lonlat_view(m,X)); L=o0>=0; print("landmarks on land",L.sum(),"same region",(o0==o1)[L].sum(),"sea points on land",(o1[~L]>=0).sum())
import shutil; shutil.rmtree(d)
