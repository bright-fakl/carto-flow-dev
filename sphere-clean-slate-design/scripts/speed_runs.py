import warnings; warnings.filterwarnings("ignore")
import time, sys, numpy as np
from quick import *; from crossings import valid
from carto_flow.data import *
P=lambda e:(2**e-1)*100
def run(lab,g,val,sph,**k):
    v=g[val].to_numpy(float)
    for r in range(3):
        t0=time.perf_counter(); m=read(g,sph); t1=time.perf_counter(); Y,h,n=quick(m,v,**k); t2=time.perf_counter()
    print(lab,"sphere" if sph else "plane",k,"read %.2f flow %.2f s"%(t1-t0,t2-t1),"steps",len(h)-1,"fields",n,"mean/max %.2f/%.1f"%tuple(P(h[-1])),"crossings",valid(m,Y),flush=True); return m,Y
if __name__=="__main__":
    s=load_us_census(population=True)
    for sph in (False,True):
        for k in (dict(dmax=.6),dict(dmax=1.),dict(dmax=2.),dict(dmax=.6,order=1),dict(dmax=1.,knots=.05),dict(dmax=1.,knots=.1),dict(dmax=1.,knots=.1,kmax=20),dict(dmax=.6,knots=.05)): run("states",s,"Population",sph,**k)
