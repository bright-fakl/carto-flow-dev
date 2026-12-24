import sys, importlib, warnings, numpy as np, shapely, hashlib
warnings.filterwarnings("ignore")
import os
BASE=os.environ["BASE_SRC"]; NEW=os.environ["NEW_SRC"]  # src/ of main (f8bf078) and of the branch
import importlib.util
def load(src,name):
    spec=importlib.util.spec_from_file_location(name,src+"/carto_flow/__init__.py",submodule_search_locations=[src+"/carto_flow"])
    m=importlib.util.module_from_spec(spec); sys.modules[name]=m; spec.loader.exec_module(m); return m
load(BASE,"base"); load(NEW,"new")
OM=importlib.import_module("base.compaction.mesh"); OE=importlib.import_module("base.compaction.engine")
NM=importlib.import_module("new.compaction.mesh"); NE=importlib.import_module("new.compaction.engine")
rp=importlib.import_module("new._map").read_polygons
data=importlib.import_module("new.data")
def same(a,b):
    if not (np.array_equal(a.X,b.X) and np.array_equal(a.outline,b.outline) and a.spacing==b.spacing and len(a.rings)==len(b.rings) and len(a.arcs)==len(b.arcs) and len(a.islands)==len(b.islands)): return False
    return all(x[:2]==y[:2] and np.array_equal(x[2],y[2]) for x,y in zip(a.rings,b.rings)) and all(np.array_equal(x,y) for x,y in zip(a.arcs,b.arcs)) and all(r==s and shapely.equals_exact(p,q,0) for (r,p),(s,q) in zip(a.islands,b.islands))
def check(name,g):
    g=shapely.force_2d(np.asarray(g,dtype=object))
    a=OM.build_mesh(list(g)); b=NM.build_mesh(rp(g))
    x=OE.coast_share(list(g)); y=NE.coast_share(list(importlib.import_module("new._map").view(rp(g))))
    print(f"{name:34s} n={len(g):5d} mesh identical={same(a,b)} vertices={len(a.X)}/{len(b.X)} rings={len(a.rings)}/{len(b.rings)} coast share max diff={np.abs(x-y).max():.1e}",flush=True)
us=data.load_us_states(); w=data.load_world()
check("US states, equal-area auto-like", us.to_crs(5070).geometry)
check("US states, as given (degrees)", us.geometry)
check("US states, EPSG 3857", us.to_crs(3857).geometry)
check("world, Equal Earth", w.to_crs(8857).geometry)
check("world, degrees", w.geometry)
af=w[w.continent=="Africa"] if "continent" in w else w
check("Africa, 6933", af.to_crs(6933).geometry)
# neighbors without shared points
from shapely.geometry import box
check("T-junction and near points", [box(0,0,10,10), box(10,2,20,8), box(10+1e-9,8,20,12)])
