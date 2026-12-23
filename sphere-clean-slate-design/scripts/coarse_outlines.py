import warnings; warnings.filterwarnings("ignore")
import time, numpy as np, shapely
from landmass import *; from crossings import valid
from carto_flow.data import *
W=load_world(); U=load_us_states()
sets={"Africa":W[W.continent=="Africa"],"world":W}
for nm,g in sets.items():
    for tol in (0,1.,3.):
        q=g.copy().reset_index(drop=True)
        if tol: q["geometry"]=shapely.coverage_simplify(np.asarray(q.geometry),tol); q=q[~q.is_empty].reset_index(drop=True)
        m=read(q,True); v=q.pop_est.to_numpy(float)
        for sp in (None,np.radians(1.)):
            t=time.time(); Y,h,_=flow2(m,v,near=.15,maxstep=60,split_at=sp); t=time.time()-t; mm=flow2.map; print(nm,"simplified %g"%tol,"split" if sp else "own points only",len(q),"points",len(m.points),"->",len(Y),"steps",len(h)-1,"%.1fs"%t,"mean/max err %",(h[-1]*100).round(3),"crossings in",valid(m,m.points),"out",valid(mm,Y),flush=True)
