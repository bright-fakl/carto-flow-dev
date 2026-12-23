"""Component options at the library's tolerances: pre-scaling followed by the plain flow, and landmass motion with the faster field."""
import warnings; warnings.filterwarnings("ignore")
import time, sys, numpy as np, landmass
from landmass import *; from crossings import valid; from quick import *; from fast import Field
from carto_flow.data import *
CACHE={}
def fastvel(Y,a,b,w,sph,theta=.5,leaf=24,tree=None):
    k=(len(Y),len(a)); P=np.vstack([a,b]); n=len(a); e=np.arange(n)
    if k not in CACHE: CACHE[k]=FV(Y,P,e,e+n,sph)
    F=CACHE[k]; F.theta=theta; return F(Y,P,w)
class FV:
    def __init__(s,Y,P,ea,eb,sph):
        from fast import build
        s.sphere=sph; s.eo,s.lo,s.hi,s.left=build(.5*(P[ea]+P[eb]),16); s.ea,s.eb=ea[s.eo],eb[s.eo]; s.to,tl,th,l=build(Y,24); k=l<0; s.tl,s.th=tl[k],th[k]
    def __call__(s,Y,P,w):
        from fast import moments2, field
        w=w[s.eo]; C,r,Q=moments2(P,s.ea,s.eb,w,s.lo,s.hi,s.left,3); o,_,_=field(Y[s.to],s.tl,s.th,P,s.ea,s.eb,w,s.lo,s.hi,s.left,C,r,Q,s.theta,s.sphere,0.); V=np.empty_like(o); V[s.to]=o; return V
import inspect
src=inspect.getsource(landmass.flow2).replace("tree_velocity","fastvel").replace("if err.max()<tol: break","if (errors(A,v/v.sum()*A0.sum()).mean()<np.log2(1+mt) and errors(A,v/v.sum()*A0.sum()).max()<np.log2(1+xt)): break").replace("def flow2(m,values,","def flow4(m,values,mt=.05,xt=.1,")
exec(src)
def prescale(m,v,exact):
    """scale every landmass about its center; exact=False: only those that shrink"""
    nc,lab=pieces(m); A=m.areas(); T=v/v.sum()*A.sum(); dl=lab[m.a]; key=dl*m.n+m.reg; u,inv=np.unique(key,return_inverse=True); mp=Map(m.sphere,m.points,m.a,m.b,inv,len(u)); pa=np.abs(mp.areas()); pc,pr=u//m.n,u%m.n
    tot=np.bincount(pr,pa,m.n); C=np.bincount(pc,pa,nc); Tc=np.bincount(pc,T[pr]*pa/tot[pr],nc); f=np.sqrt(Tc/C); f=f if exact else np.minimum(f,1.); P=m.points.copy()
    for c in range(nc):
        i=np.flatnonzero(lab==c); y=P[i]
        if m.sphere:
            z=y.mean(0); z/=np.linalg.norm(z); co=np.clip(y@z,-1,1); s1=np.sqrt((1-co)/2); s2=np.clip(f[c]*s1,0,1); c2=1-2*s2**2; t=y-co[:,None]*z; t/=np.maximum(np.linalg.norm(t,axis=1),1e-300)[:,None]; P[i]=c2[:,None]*z+np.sqrt(np.maximum(1-c2**2,0))[:,None]*t
        else: z=y.mean(0); P[i]=z+f[c]*(y-z)
    return Map(m.sphere,P,m.a,m.b,m.reg,m.n)
P_=lambda e:(2**e-1)*100
if __name__=="__main__":
    W=load_world(); s=load_us_census(population=True); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
    for lab,g,val,sph in (("world",W,"pop_est",True),("world -2",w,"pop_est",True),("states",s,"Population",False)):
        m=read(g,sph); v=g[val].to_numpy(float); nc,l=pieces(m)
        for th in (.35,.5):
            CACHE.clear(); 
            for r in range(2): t=time.perf_counter(); Y,h,_=flow4(m,v,dmax=1.,theta=th,floor=1e-9 if lab!="world" else 1e-3,maxstep=40); t=time.perf_counter()-t
            T=v/v.sum()*m.areas().sum(); e=errors(m.areas(Y),T); print(lab,"landmass motion theta",th,"%.2fs"%t,"steps",len(h)-1,"mean/max %.2f/%.1f"%(P_(e.mean()),P_(e.max())),"crossings",valid(m,Y),flush=True)
        for ex in (False,True):
            q=prescale(m,v,ex); T=v/v.sum()*m.areas().sum(); c0=valid(q,q.points); k=T.sum()/q.areas().sum(); t=time.perf_counter()
            # the targets stay those of the input
            Y,h,n=quick_T(q,T,dmax=1.,theta=.35,maxstep=40) if False else quick(q,v,dmax=1.,theta=.35,maxstep=40,total=m.areas().sum()); t=time.perf_counter()-t
            e=errors(m.areas(Y),T); print(lab,"prescale-exact" if ex else "prescale (shrink only)","crossings after scaling",c0,"flow %.2fs"%t,"steps",len(h)-1,"mean/max %.2f/%.1f"%(P_(e.mean()),P_(e.max())),"crossings",valid(m,Y),flush=True)
