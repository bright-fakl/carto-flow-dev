"""runs that used to end with 'enclosed both poles': the model with areas followed from step to step"""
from flow_common import *; from gridflow import _areas; import geopandas as gpd
from shapely.geometry import box
def follow(m):
    raw=lambda P: _areas(P,m.a,m.b,m.reg,m.n,True); last=[None]
    def f(P=None):
        A=raw(m.points if P is None else P)
        if last[0] is None: A=np.where(A<-1e-9,A+4*np.pi,A)
        else: A=A+4*np.pi*np.round((last[0]-A)/(4*np.pi))
        last[0]=A; return A
    m.areas=f; return m
def run(lab,g,v,G,**k):
    m=follow(read(g,True)); lo=[9.]; f=m.areas
    def h(V,R,mm,X,s): lo[0]=min(lo[0],f(X).min()*RE**2/1e6); return V
    t=time.perf_counter()
    try: mm,X,i=flow(m,np.asarray(v,float),sphere_grid(G),options=MorphOptions(show_progress=False,**k),hook=h); e=i["err"]; r="%s %d mean/max %.2f/%.1f nan %d"%(i["status"],i["n"],e.mean_error_pct,e.max_error_pct,np.isnan(X).sum())
    except Exception as x: r="RAISED "+repr(x)[:90]
    print(lab,G,k,r,"smallest area met %.3g km2"%lo[0],"%.1fs"%(time.perf_counter()-t),flush=True)
if __name__=="__main__":
    import sys
    from gridflow import _areas
    b=[box(l,65,l+10,75) for l in (0,10,20,30)]; g=gpd.GeoDataFrame(geometry=shapely.segmentize(b,1.),crs=4326); run("blocks",g,[1,1e5,1,1],32)
    W=load_world(); w=W[(W.pop_est>0)&(W.continent!="Seven seas (open ocean)")&(W.gdp_md_est>0)].reset_index(drop=True)
    rng=np.random.default_rng(0); n=0
    from collections import Counter
    c=Counter(); t=time.time()
    for sd in range(24):
        v=np.random.default_rng(sd).lognormal(0,2.5,len(w)); m=follow(read(w,True))
        try: mm,X,i=flow(m,v,sphere_grid(64),options=MorphOptions(show_progress=False)); c[i["status"]]+=1; c["neg"]+=int((mm.areas(X)<0).any())
        except Exception as x: c["RAISED "+repr(x)[:60]]+=1
    print("24 random",dict(c),"%.0fs"%(time.time()-t),flush=True)
    for G in (64,128): run("world gdp",w,w.gdp_md_est,G,stall_patience=None,n_iter=5000)
