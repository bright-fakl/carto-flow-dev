import warnings; warnings.filterwarnings("ignore")
import numpy as np, matplotlib.pyplot as plt, time, geopandas as gpd, shapely, cProfile, pstats
from repair_dense_runs import *; from rubber_sheet import dcn; from quick import quick; from view import rings, polygons
from carto_flow import create_flow_cartogram, MorphOptions
s=load_us_census(population=True); m=read(s,False); v=s.Population.to_numpy(float)
w=load_world()
try: create_flow_cartogram(w,"pop_est",projection="sphere",options=MorphOptions(show_progress=False,validity="repair-crossings",n_iter=2)); print("repair on sphere accepted")
except Exception as e: print("repair on sphere:",type(e).__name__,str(e)[:200])
quick(m,v,theta=.35)
import fast, quick as qk; T={}
def timed(mod,name,lab):
    f=getattr(mod,name)
    def g(*a,**k): t=time.perf_counter(); r=f(*a,**k); T[lab]=T.get(lab,0)+time.perf_counter()-t; return r
    setattr(mod,name,g)
for n in ("moments2","field","build"): timed(fast,n,n)
t=time.perf_counter(); quick(m,v,theta=.35); print("total %.2f"%(time.perf_counter()-t),{k:round(x,3) for k,x in T.items()})
b=s.total_bounds; gx=[np.column_stack([np.full(400,x),np.linspace(b[1]-1e5,b[3]+1e5,400)]) for x in np.linspace(b[0]-1e5,b[2]+1e5,16)]+[np.column_stack([np.linspace(b[0]-1e5,b[2]+1e5,400),np.full(400,y)]) for y in np.linspace(b[1]-1e5,b[3]+1e5,10)]; L=np.vstack(gx)
Y,h,_=quick(m,v,theta=.35,passengers=L); lib=create_flow_cartogram(s,"Population",options=MorphOptions(show_progress=False),landmarks={"l":gpd.GeoDataFrame(geometry=[shapely.LineString(x) for x in gx],crs=s.crs)})
D,_=dcn(m,v,60); n=len(m.points)
fig,ax=plt.subplots(2,2,figsize=(11,7.4)); c=[plt.cm.Set3(i%12) for i in range(m.n)]
G=lambda P:[polygons(rings(m,P,r)) for r in range(m.n)]
for a,t,g,l in ((ax[0,0],"Input",G(m.points),gx),(ax[0,1],"Library today, grid of 256 cells",list(lib.to_geodataframe().geometry),[shapely.get_coordinates(x) for x in lib.get_landmarks()["l"].geometry]),(ax[1,0],"Line integrals (this page's method)",G(Y[:n]),np.split(Y[n:],len(gx))),(ax[1,1],"Rubber sheet of 1985",G(D),[])):
    gpd.GeoSeries(g).plot(ax=a,color=c,edgecolor="#444",lw=.35); [a.plot(*x.T,color="#1f5fa8",lw=.6) for x in l]; a.set_title(t,fontsize=11); a.set_axis_off(); a.set_xlim(b[0]-4e5,b[2]+4e5); a.set_ylim(b[1]-4e5,b[3]+4e5)
plt.tight_layout(); plt.savefig("methods.png",dpi=130)
