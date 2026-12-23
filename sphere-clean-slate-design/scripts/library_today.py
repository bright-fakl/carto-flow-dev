import warnings; warnings.filterwarnings("ignore")
import time, numpy as np, shapely
from model import *
from carto_flow.data import *
from carto_flow import create_flow_cartogram, MorphOptions
W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True); v=w.pop_est.to_numpy(float)
s=load_us_census(population=True)
def rep(lab,A0,A1,v,t,pts):
    T=np.maximum(v/v.sum()*A0.sum(),1e-3*A0.mean()); r=np.abs(A1/T-1)*100; print(lab,"%.1fs"%t,"points",pts,"regions within 1%%: %d of %d, within 5%%: %d; median %.3f mean %.3f max %.1f"%((r<1).sum(),len(r),(r<5).sum(),np.median(r),r.mean(),r.max()),flush=True)
for lab,g,val,proj,sph in (("world",w,"pop_est","sphere",True),("states",s,"Population",None,False)):
    for G in (512,1024):
        for cs in ("none","flow"):
            t=time.time(); c=create_flow_cartogram(g,val,projection=proj,options=MorphOptions(grid=G,component_scaling=cs)); t=time.time()-t
            o=c.to_geodataframe(); a0=read(g,sph).areas(); a1=read(o,sph).areas(); rep(f"today {lab} grid {G} scaling {cs} {c.status} {c.niterations if hasattr(c,'niterations') else ''}",a0,a1,g[val].to_numpy(float),t,shapely.get_num_coordinates(o.geometry).sum())
