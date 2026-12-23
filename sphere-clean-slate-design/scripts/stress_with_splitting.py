import warnings; warnings.filterwarnings("ignore")
import time, sys, numpy as np
from landmass import *; from crossings import valid
from carto_flow.data import *
W=load_world(); m=read(W,True); n=len(W)
ws={"pop":W.pop_est.to_numpy(float),"gdp":W.gdp_md_est.to_numpy(float),"equal":np.ones(n)}
for s in range(4): ws["lognormal sigma 2 seed %d"%s]=np.random.default_rng(s).lognormal(0,2,n)
for k,v in ws.items():
  for d,sp in ((.6,np.radians(1)),(.3,np.radians(1)),(.3,np.radians(.5))):
    if k in("pop","gdp","equal") and d==.3: continue
    t=time.time(); Y,h,_=flow2(m,v,near=.15,maxstep=60,dmax=d,split_at=sp); t=time.time()-t; q=flow2.map; c=valid(q,Y)
    print(k,"dmax",d,"split at %.1f deg"%np.degrees(sp),"points",len(m.points),"->",len(Y),"steps",len(h)-1,"%.1fs"%t,"mean/max err %",(h[-1]*100).round(3),"crossings",c,flush=True)
