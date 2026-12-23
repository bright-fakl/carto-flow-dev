"""What an edge means on the grid; modulators; landmarks; save and load."""
from flow_runs import *; from view import lonlat_view; import geopandas as gpd, io, json, os
from carto_flow.flow_cartogram.anisotropy import *; from carto_flow.flow_cartogram.density import DensityBorderExtension
from turning import to_pole
s=load_us_census(population=True); W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
a=sys.argv[1]
if a=="edge":
    G=sphere_grid(256); S_=Surface(True,G,MorphOptions()); cell=np.diff(np.sin(np.linspace(-np.pi/2,np.pi/2,G.sy+1)))[:,None]*2*np.pi/G.sx
    def one(ll):
        P=lonlat_to_unit(np.array(ll,float)); n=len(P); i=np.arange(n); m=Map(True,P,i,(i+1)%n,np.zeros(n,int),1); J=m.jump_matrix(); m.jump=lambda d:J@d; return m
    for lab,ll in {"triangle around the pole at 60 N":[(0,60),(120,60),(240,60)],"square 40 x 20 degrees at 50 N":[(0,40),(40,40),(40,60),(0,60)],"triangle passing 0.1 degree from the pole":[(0,70),(179.8,75),(90,50)],"edge exactly through the pole":[(0,70),(180,70),(270,60)],"corner on the south pole":[(10,-90),(100,-60),(40,-60)],"2 degree square at 50 N":[(0,49),(2,49),(2,51),(0,51)]}.items():
        m=one(ll); A=m.areas()[0]
        for g_ in (True,False):
            r=S_.density(m,m.points,np.ones(1),0.,g_); r=r-np.round(r.min()); print(lab,"great circle" if g_ else "straight in lon/lat","grid area / true area - 1 = %+.4f"%((r*cell).sum()/A-1),"range %.3f %.3f"%(r.min(),r.max()))
    for tol in (1.,3.):
        g=w.copy(); g["geometry"]=shapely.coverage_simplify(np.asarray(w.geometry),tol); m=read(g,True); m=Map(True,m.points,m.a,m.b,m.reg,m.n); v=w.pop_est.to_numpy(float); R_=to_pole(lonlat_to_unit(np.array([[103,35.]]))[0]); q=Map(True,R_.apply(m.points),m.a,m.b,m.reg,m.n)
        for lab,mm in (("coarse %g"%tol,m),("coarse %g, pole in China"%tol,q)):
            for g_ in (True,False):
                _,X,i=flow(mm,v,G,great=g_); print(lab,"great circle" if g_ else "straight in lon/lat","points",len(X),i["status"],"mean/max %.2f/%.0f"%(i["err"].mean_error_pct,i["err"].max_error_pct),"within 10%%: %d"%(np.abs(i["err"].errors_pct)<10).sum(),"crossings",len(crossing_pairs(mm,X)))
            m2,X2,i2=flow(mm,v,G,repair=True); print("   repair: +%d, crossings %d, within 10%% %d"%(i2["added"],len(crossing_pairs(m2,X2)),(np.abs(i2["err"].errors_pct)<10).sum()))
            try: r=create_flow_cartogram(gpd.GeoDataFrame({"v":v},geometry=lonlat_view(mm),crs=4326),"v",projection="sphere",options=MorphOptions(show_progress=False)); y=read(r.to_geodataframe(),True); e=r.get_errors(); print("   library",r.status,"mean/max %.2f/%.0f"%(e.mean_error_pct,e.max_error_pct),"within 10%% %d"%(np.abs(e.errors_pct)<10).sum(),"output points",len(y.points),"crossings",len(crossing_pairs(y,y.points)),flush=True)
            except Exception as x: print("   library",type(x).__name__,str(x)[:120])
if a=="mod":
    m=read(s,False); v=s.Population.to_numpy(float); G=lib_grid(s,MorphOptions().grid if not isinstance(MorphOptions().grid,int) else 256)
    def mask(m,X,S_): c=raster(X,m.lo,m.hi,m.jump(np.ones(m.n)),S_.g.sx,S_.g.sy,*S_.geo,S_.sphere,0.,True); return np.where(c>.5,0,-1)
    for lab,k in {"BoundaryDecay 100 km, 0.2":dict(anisotropy=BoundaryDecay(1e5,.2)),"BoundaryNormalDecay 100 km, 0.2":dict(anisotropy=BoundaryNormalDecay(1e5,.2)),"tensor":dict(anisotropy=DirectionalTensor(theta=np.pi/6,Dpar=2.,Dperp=.5)),"velocity Smooth 25 km":dict(anisotropy=Smooth(25e3)),"Dx 2, Dy 0.5":dict(Dx=2.,Dy=.5),"DensityBorderExtension":dict(density_mod=DensityBorderExtension(1e5,2e5))}.items():
        o=MorphOptions(show_progress=False,**k); hk=(lambda V,R_,mm,X,S_:k["anisotropy"](*V,S_.g,mask(mm,X,S_))) if "anisotropy" in k else None; rm=(lambda R_,mm,X,S_,mean:k["density_mod"](R_,S_.g,mask(mm,X,S_),mean)) if "density_mod" in k else None
        _,X,i=flow(m,v,G,o,hook=hk,rhomod=rm); r=create_flow_cartogram(s,"Population",options=o); e=r.get_errors(); q=read(r.to_geodataframe(),False)
        m2,X2,i2=flow(m,v,G,o,hook=hk,rhomod=rm,repair=True)
        print(lab,"model",i["status"],i["n"],"max %.1f crossings %d repaired %d +%d"%(i["err"].max_error_pct,len(crossing_pairs(m,X)),len(crossing_pairs(m2,X2)),i2["added"]),"| library",r.status,"max %.1f crossings %d"%(e.max_error_pct,len(crossing_pairs(q,q.points))),flush=True)
