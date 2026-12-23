import warnings; warnings.filterwarnings("ignore")
import time, numpy as np
from model import *
from carto_flow.data import *
w=load_world(); s=load_us_census(population=True)
for name,g,sph,val in [("world sphere",w,True,"pop_est"),("states sphere",s,True,"Population"),("states plane",s,False,"Population")]:
    t=time.time(); m=read(g,sph); tr=time.time()-t
    A=m.areas()*(R*R if sph else 1)
    print(name,"in",m.n_input,"pts",len(m.points),"edges",m.ne,"cancelled",m.n_cancel,"read %.2f"%tr,"total area",A.sum()/1e12, "min",A.min()/1e6)
    X=m.points if sph else np.column_stack([m.points,0*m.points[:,0]])/np.ptp(m.points)
    wj=m.jumps(np.log(g[val].to_numpy(float)/m.areas())); a,b=X[m.lo],X[m.hi]
    direct(X[:5],a,b,wj,sph); tree_velocity(X[:5],a,b,wj,sph)
    t=time.time(); v=direct(X,a,b,wj,sph); td=time.time()-t
    for th in (.7,.5,.35):
        t=time.time(); u=tree_velocity(X,a,b,wj,sph,th); tt=time.time()-t
        print("  direct %.2f s  tree %.3f s th=%.2f relerr rms %.1e max %.1e"%(td,tt,th,np.sqrt(((u-v)**2).sum()/(v**2).sum()),np.abs(u-v).max()/np.abs(v).max()))
    for d in (.3,.6):
        t=time.time(); Y,h,_=flow(m,g[val],dmax=d); print("  flow dmax",d,"%.1f s"%(time.time()-t),"steps",len(h)-1,"mean/max err %",100*h[-1],[round(100*x[1],2) for x in h[-6:]])
