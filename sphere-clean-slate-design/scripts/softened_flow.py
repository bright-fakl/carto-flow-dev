"""Plain flow with repair during the run. A new point is put on the INPUT edge and replayed through every recorded step, so it exists in all states."""
import time, numpy as np
from quick import *; from overlap_measures import *
from fast import build, moments2
from softened_field import field_s as field
class Rec:
    """one recorded field: borders at that moment and their weights"""
    def __init__(s,X,ea,eb,w,sph,theta,eps2,tree): s.X,s.w,s.sph,s.theta,s.eps2=X,w,sph,theta,eps2; s.eo,s.lo,s.hi,s.left=tree; s.ea,s.eb=ea[s.eo],eb[s.eo]; s.M=None
    def __call__(s,Y,tt=None):
        w=s.w[s.eo]
        if s.M is None: s.M=moments2(s.X,s.ea,s.eb,w,s.lo,s.hi,s.left,3)
        to,tl,th,l=tt or build(Y,24); k=l<0; o,_,_=field(Y[to],tl[k],th[k],s.X,s.ea,s.eb,w,s.lo,s.hi,s.left,*s.M,s.theta,s.sph,s.eps2[s.eo]); V=np.empty_like(o); V[to]=o; return V
def grow(m,edges,P0):
    """put a point in the middle of these edges; P0 are input positions of all points"""
    new=np.full(m.ne,-1); new[edges]=len(P0)+np.arange(len(edges)); p=(P0[m.lo[edges]]+P0[m.hi[edges]])/2
    if m.sphere: p/=np.linalg.norm(p,axis=1)[:,None]
    k=new[m.inv]; h=k>=0; P=np.vstack([P0,p])
    return Map(m.sphere,P,np.r_[m.a[~h],m.a[h],k[h]],np.r_[m.b[~h],k[h],m.b[h]],np.r_[m.reg[~h],m.reg[h],m.reg[h]],m.n),P
def flow_soft(m,values,repair=True,local=0.,region=0.,sharpen=0.,mean_tol=.05,max_tol=.1,dmax=1.,theta=.35,soft=0.,maxstep=40,total=None,rounds=14,hmin=2e-6,cap=None,every=1):
    sph=m.sphere; dim=2+sph; sc=1. if sph else np.ptp(m.points); m=Map(sph,m.points/sc,m.a,m.b,m.reg,m.n); P0=m.points; X=P0 if sph else np.column_stack([P0,0*P0[:,0]]); up=lambda p:p if sph else np.column_stack([p,0*p[:,0]])
    v=np.asarray(values,float); A=m.areas(); T=v/v.sum()*(A.sum() if total is None else total/sc**2); size=np.sqrt(A.mean()); S=m.jump_matrix(); rec=[]; states=[X[:,:dim].copy()]; hist=[]; n0=len(X); cap=cap or max(5000,n0//5); tr=tt=None; trep=0.; log=[]
    ret=lambda Y:Y/np.sqrt(np.einsum("ij,ij->i",Y,Y))[:,None] if sph else Y
    for it in range(maxstep+1):
        A=m.areas(X[:,:dim]); er=errors(A,T); hist.append((er.mean(),er.max())); stop=(er.mean()<np.log2(1+mean_tol) and er.max()<np.log2(1+max_tol)) or it==maxstep
        if repair and it and (stop or it%every==0):
            # split only edges that are longer than hmin in the input; keep a round only if it leaves fewer crossings, stop after two rounds without gain
            t0=time.perf_counter(); c=crossing_pairs(m,X[:,:dim]); first=len(c); best=(len(c),m,P0,X,states); bad=0
            for r in range(rounds):
                if not len(c) or len(X)-n0>cap: break
                e=np.unique(c); e=e[np.linalg.norm(P0[m.lo[e]]-P0[m.hi[e]],axis=1)>hmin]
                if not len(e): break
                m,P0=grow(m,e,P0); Z=up(P0[len(X):]); hs=[Z]
                for f1,f2 in rec: Z=ret(Z+f2(ret(Z+.5*f1(Z)))); hs.append(Z)
                X=np.vstack([X,Z]); states=[np.vstack([s,h[:,:dim]]) for s,h in zip(states,hs)]; c=crossing_pairs(m,X[:,:dim])
                if len(c)<best[0]: best=(len(c),m,P0,X,states); bad=0
                else:
                    bad+=1
                    if bad==3: break
            _,m,P0,X,states=best
            log.append((it,first,len(crossing_pairs(m,X[:,:dim])),len(X)-n0)); S=m.jump_matrix(); tr=tt=None; trep+=time.perf_counter()-t0
            if stop:
                A=m.areas(X[:,:dim]); er=errors(A,T); hist[-1]=(er.mean(),er.max()); stop=(er.mean()<np.log2(1+mean_tol) and er.max()<np.log2(1+max_tol)) or it==maxstep
        if stop: break
        w=S@np.clip(np.log(T/np.maximum(A,1e-3*T)),-dmax,dmax)
        if tr is None: tr=build(.5*(X[m.lo]+X[m.hi]),16); tt=build(X,24)
        k=len(rec); e0=soft*size*(sharpen**k if sharpen else 1.)
        def eps(Y):   # local: local times the length of the edge, averaged with its neighbors at both ends
            if region:   # region times the size of the smaller of the two regions at the edge
                a=np.sqrt(np.maximum(m.areas(Y[:,:dim]),1e-12)); q=np.full(m.ne,np.inf); np.minimum.at(q,m.inv,a[m.reg]); return (region*(sharpen**k if sharpen else 1.)*q)**2
            if not local: return np.full(m.ne,e0**2)
            L=np.linalg.norm(Y[m.lo]-Y[m.hi],axis=1); n=len(Y); c=np.bincount(m.lo,minlength=n)+np.bincount(m.hi,minlength=n); a=(np.bincount(m.lo,L,n)+np.bincount(m.hi,L,n))/np.maximum(c,1); return (local*(sharpen**k if sharpen else 1.)*(a[m.lo]+a[m.hi])/2)**2+e0**2
        f1=Rec(X,m.lo,m.hi,w,sph,theta,eps(X),tr); H=ret(X+.5*f1(X,tt)); f2=Rec(H,m.lo,m.hi,w,sph,theta,eps(H),tr); X=ret(X+f2(H,tt)); rec.append((f1,f2)); states.append(X[:,:dim].copy())
    m.points=m.points*sc; return m,X[:,:dim]*sc,np.array(hist),dict(added=len(X)-n0,log=log,repair_s=trep,states=[s*sc for s in states])
