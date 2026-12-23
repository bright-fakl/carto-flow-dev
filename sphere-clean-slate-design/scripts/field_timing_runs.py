import warnings; warnings.filterwarnings("ignore")
import time, numpy as np
from fast import *; from model import *
from carto_flow.data import *
s=load_us_census(population=True); W=load_world()
for lab,g,val,sph in (("states",s,"Population",False),("states",s,"Population",True),("world",W,"pop_est",True)):
    m=read(g,sph); X=m.points if sph else np.column_stack([m.points,0*m.points[:,0]])/np.ptp(m.points)
    v=g[val].to_numpy(float); w=np.clip(np.log(v/v.sum()*m.areas().sum()/m.areas()),-1,1); w=m.jumps(w)
    D=direct(X,X[m.lo],X[m.hi],w,sph)
    for th,lf,tl in ((.7,16,24),(.6,16,24),(.5,16,24),(.7,8,16),(.7,16,16),(.8,16,24),(.7,32,32)):
        F=Field(X,len(X),m.lo,m.hi,sph,th,lf,tl); F(X,w); t=time.perf_counter()
        for _ in range(5): V=F(X,w)
        t=(time.perf_counter()-t)/5; tb=time.perf_counter(); Field(X,len(X),m.lo,m.hi,sph,th,lf,tl); tb=time.perf_counter()-tb
        print(lab,sph,th,lf,tl,"%.1f ms"%(t*1e3),"build %.0f ms"%(tb*1e3),"rms err %.1e"%np.sqrt(((V-D)**2).sum()/(D**2).sum()),"near %.0f far %.0f"%(F.near,F.far),flush=True)
