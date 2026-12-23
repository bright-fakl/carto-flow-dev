import warnings; warnings.filterwarnings("ignore")
import time, collections, numpy as np
from landmass import *; from crossings import valid; from support_points import split
from carto_flow.data import *
W=load_world(); m0=read(W,True); v=W.pop_est.to_numpy(float); nc,l=pieces(m0)
own=collections.defaultdict(set)
for e,r in zip(m0.inv,m0.reg): own[e].add(W.name[r])
for near,dmax in ((0,.6),(.15,.6),(.5,.6),(1,.6),(.5,.3)):
    t=time.time(); Y,h,_=flow2(m0,v,near=near,dmax=dmax); t=time.time()-t; c=valid(m0,Y)
    x=sum(l[m0.lo[i]]!=l[m0.lo[j]] for i,j in valid.bad); cn=collections.Counter("/".join(sorted(own[i]|own[j])[:3]) for i,j in valid.bad)
    print(near,dmax,"steps",len(h)-1,"%.1fs"%t,(h[-1]*100).round(4),"crossings",c,"between",x,cn.most_common(9),flush=True)
