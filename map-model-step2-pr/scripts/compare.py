"""run one group of cases and pickle the results; argv: out.pkl group"""
import sys, warnings, pickle, time, resource; warnings.filterwarnings("ignore")
import numpy as np, shapely, geopandas as gpd
from carto_flow import create_flow_cartogram
from carto_flow.flow_cartogram import MorphOptions, LadderSpec
from carto_flow.flow_cartogram import CartogramWorkflow
from carto_flow.data import load_us_census, load_world
import carto_flow.flow_cartogram as F
out_path, group = sys.argv[1], sys.argv[2]
def data(name):
    if name=="states": return load_us_census(population=True),"Population"
    if name=="counties":
        g=load_us_census(population=True,level="county"); return g,"Population"
    W=load_world().to_crs("ESRI:54009"); return W,"pop_est"
def cases(name):
    g,c=data(name)
    ext=g.total_bounds
    pts=gpd.GeoDataFrame(geometry=list(g.geometry.representative_point()[:20]),crs=g.crs)
    lines=gpd.GeoDataFrame(geometry=[shapely.LineString([(ext[0],ext[1]),(ext[2],ext[3])]).segmentize((ext[2]-ext[0])/100)],crs=g.crs)
    co=np.column_stack([a.ravel() for a in np.meshgrid(np.linspace(ext[0],ext[2],20),np.linspace(ext[1],ext[3],20))])
    base=dict(default={}, grid128=dict(grid=128), flow=dict(component_scaling="flow"), prescale=dict(component_scaling="prescale"),
      crossings=dict(validity="repair-crossings",grid=128), quadtree=dict(validity="repair-quadtree",grid=128),
      ladder=dict(grid=LadderSpec(64,3)), auto=dict(grid="auto"), ladder_rep=dict(grid=LadderSpec(64,3),validity="repair-crossings"),
      ladder_quad=dict(grid=LadderSpec(64,3),validity="repair-quadtree"), ladder_flow=dict(grid=LadderSpec(64,3),component_scaling="flow"),
      center=dict(density_rasterization="center",grid=128), internals=dict(save_internals=True,grid=128,component_scaling="flow"),
      lag=dict(wait_for_lagging_regions=True,grid=128), adaptive_off=dict(adaptive_dt=False,grid=128), snap=dict(snapshot_every=10,grid=128),
      aniso=dict(anisotropy=F.DirectionalTensor(theta=30,Dpar=2.0,Dperp=1.0),grid=128),
      border=dict(density_mod=F.DensityBorderExtension(extension_width=5e4,transition_width=1e5),grid=128),
    )
    for k,kw in base.items(): yield k,kw,{}
    yield "landmarks",dict(grid=128),dict(landmarks={"p":pts,"l":lines},displacement_coords=co)
    yield "landmarks_probes",dict(grid=128,landmark_probes=20),dict(landmarks={"p":pts})
    yield "landmarks_quad",dict(grid=128,validity="repair-quadtree"),dict(landmarks={"p":pts,"l":lines},displacement_coords=co)
    yield "landmarks_prescale",dict(grid=128,component_scaling="prescale"),dict(landmarks={"p":pts},displacement_coords=co)
def record(r):
    out=dict(status=r.status.value,n=r.niterations,best=r.snapshots.best_iteration if hasattr(r.snapshots,"best_iteration") else None,
        errors=[(s.iteration,s.errors.mean_error_pct,s.errors.max_error_pct) for s in r.snapshots.snapshots],
        geom=[shapely.get_coordinates(np.asarray(s.geometry,dtype=object)) for s in r.snapshots.snapshots],
        types=[[x.geom_type for x in s.geometry] for s in r.snapshots.snapshots],
        rings=[shapely.get_num_coordinates(np.asarray(s.geometry,dtype=object)) for s in r.snapshots.snapshots],
        invalid=r.invalid_regions, unresolved=r.n_unresolved,
        lineage=None if r.vertex_lineage is None else r.vertex_lineage.to_dict())
    s=r.snapshots.snapshots[-1]
    if s.landmarks is not None: out["landmarks"]=shapely.get_coordinates(np.asarray(s.landmarks,dtype=object))
    if s.coords is not None: out["coords"]=np.asarray(s.coords)
    for a in ("probe_positions","landmark_area_scaling","coords_area_scaling"):
        if getattr(s,a) is not None: out[a]=np.asarray(getattr(s,a))
    if r.internals is not None: out["internals"]=[(x.rho,x.vx) for x in r.internals.snapshots[:3]]
    return out
# warm up the compiled kernels
g,c=data("states"); create_flow_cartogram(g,c,projection=None,options=MorphOptions(grid=64,show_progress=False))
g,c=data(group)
only=sys.argv[3].split(",") if len(sys.argv)>3 else None
res={}
for name,kw,extra in cases(group):
    if only and name not in only: continue
    try:
        t=time.perf_counter(); r=create_flow_cartogram(g,c,projection=None,options=MorphOptions(show_progress=False,**kw),**extra); t=time.perf_counter()-t
        res[name]=record(r); res[name]["time"]=t
    except Exception as e:
        res[name]=dict(error=f"{type(e).__name__}: {e}")
    print(name,res[name].get("status",res[name].get("error")),res[name].get("n"),round(res[name].get("time",0),2),flush=True)
pickle.dump(res,open(out_path,"wb"))
