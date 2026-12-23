"""Plain flow tuned for speed, with the stopping rule and error definition of the library."""
import time, numpy as np
from numba import njit, prange
from model import *; from fast import Field
def errors(A,T,fl=1e-3):
    e=np.where(T>0,np.minimum(fl*T.mean(),T/4),fl*T.mean()); return np.abs(np.log2(np.maximum(A,e)/np.maximum(T,e)))
@njit(cache=True)
def chains(n, lo, hi, X, h, kmax):
    """knots along the borders; every other point gets two knots and a fraction of the arc length between them"""
    deg=np.zeros(n,np.int64); nb=np.full((n,2),-1)
    for e in range(len(lo)):
        for a,b in ((lo[e],hi[e]),(hi[e],lo[e])):
            if deg[a]<2: nb[a,deg[a]]=b
            deg[a]+=1
    i0=np.arange(n); i1=np.arange(n); t=np.zeros(n); seen=np.zeros(n,np.bool_); knot=np.zeros(n,np.bool_)
    def_ends=np.flatnonzero(deg!=2)
    for q in range(2):
        starts=def_ends if q==0 else np.arange(n)
        for s in starts:
            if q==1 and seen[s]: continue
            knot[s]=True; seen[s]=True
            # every edge leaving s: found by scanning its neighbours lazily for degree 2 starts only
            if q==1:
                walk(s,nb[s,0],nb,deg,seen,knot,X,h,kmax,i0,i1,t)
        if q==0:
            for e in range(len(lo)):
                for a,b in ((lo[e],hi[e]),(hi[e],lo[e])):
                    if deg[a]!=2 and deg[b]==2 and not seen[b]: walk(a,b,nb,deg,seen,knot,X,h,kmax,i0,i1,t)
    return i0,i1,t,knot
@njit(cache=True)
def walk(s,b,nb,deg,seen,knot,X,h,kmax,i0,i1,t):
    last=s; prev=s; cur=b; L=0.; stack=[0]; arc=[0.]; stack.clear(); arc.clear()
    while True:
        L+=np.sqrt(((X[cur]-X[prev])**2).sum()); end=deg[cur]!=2 or seen[cur]
        if end or L>=h or len(stack)>=kmax:
            for k in range(len(stack)): i0[stack[k]]=last; i1[stack[k]]=cur; t[stack[k]]=arc[k]/max(L,1e-300)
            stack.clear(); arc.clear(); L=0.; last=cur; knot[cur]=True
            if end: return
        else: stack.append(cur); arc.append(L)
        seen[cur]=True; nx=nb[cur,0] if nb[cur,0]!=prev else nb[cur,1]; prev=cur; cur=nx
def quick(m,values,mean_tol=.05,max_tol=.1,dmax=1.,order=2,theta=.7,maxstep=60,knots=None,total=None,kmax=8,floor=0.,soft=0.,passengers=None,prof=None):
    sph=m.sphere; sc=1. if sph else np.ptp(m.points); X=(m.points if sph else np.column_stack([m.points,0*m.points[:,0]]))/sc; dim=2+sph; nb=len(X)
    ref=X[m.a]; A=m.areas(X[:,:dim]); v=np.asarray(values,float); T=v/v.sum()*(A.sum() if total is None else total/sc**2); T0=np.maximum(T,floor*T.mean()); S=m.jump_matrix()
    if passengers is not None: X=np.vstack([X,(passengers if sph else np.column_stack([passengers,0*passengers[:,0]]))/sc])
    if knots:
        i0,i1,t,kn=chains(nb,m.lo,m.hi,X[:nb],knots*np.sqrt(A.mean()),kmax); ki=np.flatnonzero(kn); inv=np.full(nb,-1); inv[ki]=np.arange(len(ki)); i0,i1,t=inv[i0],inv[i1],t[:,None]
    F=None; n=0
    def ret(Y): return Y/np.sqrt(np.einsum("ij,ij->i",Y,Y))[:,None] if sph else Y
    hist=[]
    for it in range(maxstep+1):
        A=m.areas(X[:nb,:dim]); er=errors(A,T,1e-3); hist.append((er.mean(),er.max()))
        if (er.mean()<np.log2(1+mean_tol) and er.max()<np.log2(1+max_tol)) or it==maxstep: break
        e=np.clip(np.log(T0/np.maximum(A,1e-3*T0)),-dmax,dmax); w=S@e
        if F is None: F=Field2(X,ki if knots else None,m.lo,m.hi,sph,theta); F.eps2=soft**2*A.mean()
        def vel(Y):
            V=F(Y,w)
            if knots:
                return (1-t)*V[i0]+t*V[i1]
            return V
        k1=vel(X)
        if order==3:   # two-step rule: one field per step, first step with two
            if it==0: X=ret(X+vel(ret(X+.5*k1))); n+=2
            else: X=ret(X+1.5*k1-.5*old); n+=1
            old=k1
        else: X=ret(X+k1) if order==1 else ret(X+vel(ret(X+.5*k1))); n+=order
    return X[:,:dim]*sc,np.array(hist),n
class Field2(Field):
    """velocity at a subset of the points"""
    def __init__(s,X,sub,ea,eb,sphere,theta):
        from fast import build
        s.sub=sub; s.eps2=0.; s.sphere,s.theta=sphere,theta; s.eo,s.lo,s.hi,s.left=build(.5*(X[ea]+X[eb]),16); s.ea,s.eb=ea[s.eo],eb[s.eo]
        s.to,tl,th,tleft=build(X if sub is None else X[sub],24); k=tleft<0; s.tl,s.th=tl[k],th[k]
    def __call__(s,X,w):
        from fast import moments2, field
        w=w[s.eo]; C,rad,Q=moments2(X,s.ea,s.eb,w,s.lo,s.hi,s.left,3); Y=X if s.sub is None else X[s.sub]
        o,s.near,s.far=field(Y[s.to],s.tl,s.th,X,s.ea,s.eb,w,s.lo,s.hi,s.left,C,rad,Q,s.theta,s.sphere,s.eps2); V=np.empty_like(o); V[s.to]=o; return V
def jump_matrix(m):
    from scipy.sparse import csr_matrix
    return csr_matrix((m.sg,(m.inv,m.reg)),(m.ne,m.n))
Map.jump_matrix=jump_matrix
