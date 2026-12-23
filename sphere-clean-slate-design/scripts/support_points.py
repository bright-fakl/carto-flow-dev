import warnings; warnings.filterwarnings("ignore")
import time, numpy as np
from model import *; from crossings import valid
from carto_flow.data import *
def split(m,edges):
    """support points at the middle of undirected edges, shared by every region on the edge"""
    edges=np.unique(edges); new=np.full(m.ne,-1); new[edges]=len(m.points)+np.arange(len(edges))
    p=(m.points[m.lo[edges]]+m.points[m.hi[edges]])/2
    if m.sphere: p/=np.linalg.norm(p,axis=1)[:,None]
    k=new[m.inv]; h=k>=0
    return Map(m.sphere,np.vstack([m.points,p]),np.r_[m.a[~h],m.a[h],k[h]],np.r_[m.b[~h],k[h],m.b[h]],np.r_[m.reg[~h],m.reg[h],m.reg[h]],m.n)
if __name__=="__main__":
    W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
    s=load_us_census(population=True)
    for name,g,sph,val in (("world",w,True,"pop_est"),("states",s,False,"Population")):
        m=read(g,sph); v=g[val].to_numpy(float)
        for r in range(12):
            Y,h,_=flow(m,v,dmax=.6 if r or name=="states" else .6); c=valid(m,Y); print(name,"round",r,"points",len(m.points),"steps",len(h)-1,"max err %.3f"%(100*h[-1][1]),"crossings",c,flush=True)
            if not c: break
            m=split(m,np.array(valid.bad).ravel())
