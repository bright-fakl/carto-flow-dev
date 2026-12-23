"""Flow with landmass motion: every landmass scales as a shape and moves rigidly, its regions exchange area inside it."""
import numpy as np, time
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from model import *

def pieces(m):
    """landmass of every edge: connected through shared points"""
    n=len(m.points); k,lab=connected_components(coo_matrix((np.ones(len(m.a)),(m.a,m.b)),(n,n)),directed=False)
    return k,lab

def split_edges(m,edges):
    new=np.full(m.ne,-1); new[edges]=len(m.points)+np.arange(len(edges)); p=(m.points[m.lo[edges]]+m.points[m.hi[edges]])/2
    if m.sphere: p/=np.linalg.norm(p,axis=1)[:,None]
    k=new[m.inv]; h=k>=0
    return Map(m.sphere,np.vstack([m.points,p]),np.r_[m.a[~h],m.a[h],k[h]],np.r_[m.b[~h],k[h],m.b[h]],np.r_[m.reg[~h],m.reg[h],m.reg[h]],m.n)

def flow2(m,values,tol=1e-3,dmax=.6,maxstep=80,floor=1e-3,strength=1.,near=.15,theta=.35,keep=False,split_at=None):
    sph=m.sphere; dim=m.points.shape[1]; sc=1. if sph else np.ptp(m.points)
    X=(m.points if sph else np.column_stack([m.points,0*m.points[:,0]]))/sc
    nc,lab=pieces(m); el=lab[m.lo]; dl=lab[m.a]
    # area of every (landmass, region) piece, by the same area formula on a map of pieces
    key=dl*m.n+m.reg; u,inv=np.unique(key,return_inverse=True); mp=Map(sph,m.points,m.a,m.b,inv,len(u)); pc=u//m.n; pr=u%m.n
    pl=[np.flatnonzero(lab==c) for c in range(nc)]; elc=[np.flatnonzero(el==c) for c in range(nc)]
    v=np.asarray(values,float); A0=m.areas(X[:,:dim]); T=np.maximum(v/v.sum()*A0.sum(),floor*A0.mean()); hist=[]; states=[X[:,:dim].copy()]
    def ret(Y): return Y/np.linalg.norm(Y,axis=1)[:,None] if sph else Y
    for it in range(maxstep):
        A=m.areas(X[:,:dim]); err=np.abs(A/T-1); hist.append((err.mean(),err.max()))
        if err.max()<tol: break
        e=np.clip(np.log(T/np.maximum(A,1e-3*T)),-dmax,dmax)
        pa=np.abs(mp.areas(X[:,:dim])); C=np.bincount(pc,pa,nc); D=np.bincount(pc,pa*e[pr],nc)/C
        # weight of the shape motion per landmass: fades where another landmass is close; the area rates do not change
        lam=np.full(nc,float(strength))
        if near and nc>1:
            tr=cKDTree(X); dd,jj=tr.query(X,k=24); g=np.full(nc,np.inf)
            for kk in range(1,24):
                o=lab[jj[:,kk]]!=lab; sz=np.sqrt(np.minimum(C[lab],C[lab[jj[:,kk]]])); q=np.where(o,dd[:,kk]/sz,np.inf); np.minimum.at(g,lab,q)
            lam=strength*np.clip(g/near,0,1)
        w=m.jumps(e); wi=np.bincount(m.inv,m.sg*(e[m.reg]-D[dl]),m.ne)
        solo=np.abs(wi).max()*0
        def vel(Y):
            a,b=Y[m.lo],Y[m.hi]; V=tree_velocity(Y,a,b,w,sph,theta); out=V.copy()
            for c in range(nc):
                i,j=pl[c],elc[c]; y=Y[i]
                f=tree_velocity if len(j)>400 else (lambda y,a,b,w,s,t=0:direct(y,a,b,w,s))
                own=f(y,a[j],b[j],w[j],sph,theta); ext=V[i]-own
                inner=f(y,a[j],b[j],wi[j],sph,theta) if np.abs(wi[j]).max()>1e-12 else 0*own
                L=np.linalg.norm(b[j]-a[j],axis=1); wt=np.zeros(len(Y)); np.add.at(wt,m.lo[j],L); np.add.at(wt,m.hi[j],L); wt=wt[i]
                # centre from the area vector of the outline
                q=wi[j]*0+1; cen=np.average(y,axis=0,weights=wt)
                if sph:
                    cen/=np.linalg.norm(cen); co=y@cen; s=D[c]*(co[:,None]*y-cen)/(1+co)[:,None]     # radial, divergence D: tan(angle/2)
                    M=np.eye(3)*wt.sum()-np.einsum("i,ij,ik",wt,y,y); om=np.linalg.solve(M+1e-15*np.eye(3)*wt.sum(),np.einsum("i,ij",wt,np.cross(y,ext))) if len(i)>2 else 0
                    rigid=np.cross(om,y)
                else: s=D[c]*(y-cen)/2; rigid=np.average(ext,axis=0,weights=wt)[None]
                out[i]=lam[c]*(s+rigid+inner)+(1-lam[c])*V[i]
            return out
        k1=vel(X); X=ret(X+vel(ret(X+.5*k1)))
        if split_at:
            a,b=X[m.lo],X[m.hi]; big=np.flatnonzero(np.linalg.norm(a-b,axis=1)*sc>split_at)
            while len(big):
                m=Map(sph,X[:,:dim],m.a,m.b,m.reg,m.n)
                m=split_edges(m,big); X=m.points if sph else np.column_stack([m.points,0*m.points[:,0]]); a,b=X[m.lo],X[m.hi]; big=np.flatnonzero(np.linalg.norm(a-b,axis=1)*sc>split_at)
            nc,lab=pieces(m); el=lab[m.lo]; dl=lab[m.a]; key=dl*m.n+m.reg; u,inv=np.unique(key,return_inverse=True); mp=Map(sph,m.points,m.a,m.b,inv,len(u)); pc=u//m.n; pr=u%m.n
            pl=[np.flatnonzero(lab==c) for c in range(nc)]; elc=[np.flatnonzero(el==c) for c in range(nc)]
        flow2.map=m
        if keep: states.append(X[:,:dim].copy())
    return X[:,:dim]*sc,np.array(hist),[s*sc for s in states]
