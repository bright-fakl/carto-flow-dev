"""Poles and longitude 180: the world turned so that they fall at chosen places."""
from flow_runs import *; from view import lonlat_view; import geopandas as gpd
from scipy.spatial.transform import Rotation as Ro
def to_pole(p):   # rotation that puts the unit vector p on the north pole
    z=np.array([0,0,1.]); ax=np.cross(p,z); n=np.linalg.norm(ax); return Ro.from_rotvec(ax/n*np.arctan2(n,p@z))
W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True); m=read(w,True); v=w.pop_est.to_numpy(float); G=sphere_grid(256); L=lambda *a:lonlat_to_unit(np.array([a],float))[0]
_,X0,i0=flow(m,v,G); K=np.sqrt(4*np.pi/len(w))
lib=lambda mm:create_flow_cartogram(gpd.GeoDataFrame({"v":v},geometry=lonlat_view(mm),crs=4326),"v",projection="sphere",options=MorphOptions(show_progress=False))
print("unturned: model max err %.0f"%i0["err"].max_error_pct,"crossings",len(crossing_pairs(m,X0)))
vert=m.points[np.argmin(np.linalg.norm(m.points-L(20,50),axis=1))]; e=np.argmin(np.linalg.norm(m.points[m.lo]-L(100,40),axis=1)); mid=m.points[m.lo[e]]+m.points[m.hi[e]]; mid/=np.linalg.norm(mid)
for lab,p in {"pole inside China":L(103,35),"pole inside Germany / near ocean":L(10,51),"pole on a border point":vert,"pole on the middle of a border":mid,"pole in Kansas":L(-98,38),"pole 5 km off a coast":L(-9.6,38.75)}.items():
    R_=to_pole(p); q=Map(True,R_.apply(m.points),m.a,m.b,m.reg,m.n)
    if "point" in lab: q.points[np.argmax(q.points[:,2])]=[0,0,1.]
    t=time.perf_counter(); _,X,i=flow(q,v,G); t=time.perf_counter()-t; d=np.linalg.norm(R_.inv().apply(X)-X0,axis=1)*6371; good=np.abs(i["err"].errors_pct)<10
    q2,X2,i2=flow(q,v,G,repair=True)
    out="model %.2fs mean/max %.2f/%.0f within10 %d crossings %d repaired %d (+%d) shift km median %.0f max %.0f"%(t,i["err"].mean_error_pct,i["err"].max_error_pct,good.sum(),len(crossing_pairs(q,X)),len(crossing_pairs(q2,X2)),i2["added"],np.median(d),d.max())
    try:
        t=time.perf_counter(); r=lib(q); t=time.perf_counter()-t; er=r.get_errors(); y=r.to_geodataframe(); mm=read(y,True); a=mm.areas()/mm.areas().sum(); T=v/v.sum(); true=np.abs(np.log2(a/T)); out+=" | library %.2fs mean/max %.2f/%.0f within10 %d crossings in output %d, output polygons mean err %.2f, invalid %d"%(t,er.mean_error_pct,er.max_error_pct,(np.abs(er.errors_pct)<10).sum(),len(crossing_pairs(mm,mm.points)),(2**true.mean()-1)*100,(~y.is_valid).sum())
    except Exception as x: out+=" | library %s %s"%(type(x).__name__,str(x)[:90])
    print(lab,out,flush=True)
