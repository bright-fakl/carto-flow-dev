"""Changing the velocity after it is computed: what happens to areas and crossings."""
import warnings; warnings.filterwarnings("ignore")
import time, sys, numpy as np
from scipy.spatial import cKDTree
from quick import *; from crossings import valid
from carto_flow.data import *
def flowmod(m,v,mod=None,D=(1.,1.),water=0.,theta=.35,dmax=1.,soft=0.,mean_tol=.05,max_tol=.1,maxstep=40,gain=True,extra=None):
    """mod(X, V, coast tree) -> V; D: Dx, Dy; water > 0: densities continue into the water over this distance (point sources at sea)"""
    sph=m.sphere; sc=1. if sph else np.ptp(m.points); X=(m.points if sph else np.column_stack([m.points,0*m.points[:,0]]))/sc; dim=2+sph; v=np.asarray(v,float); A0=m.areas(X[:,:dim]); T=v/v.sum()*A0.sum(); S=m.jump_matrix(); hist=[]; g=np.ones(m.n); last=None
    cnt=np.asarray((abs(S)>0).sum(1)).ravel(); coast=np.unique(np.r_[m.lo[cnt==1],m.hi[cnt==1]]); st=np.array([np.sqrt(D[0]),np.sqrt(D[1]),1.])
    F=Field2(X*st,None,m.lo,m.hi,sph,theta); F.eps2=soft**2*A0.mean()
    if water:
        import shapely; h=.012; land=shapely.union_all(ring_polys(m,X)); x=np.arange(-.15,1.15,h); b=np.r_[X.min(0)[:2],X.max(0)[:2]]; gx,gy=np.meshgrid(np.arange(b[0]-.15,b[2]+.15,h),np.arange(b[1]-.15,b[3]+.15,h)); q=np.column_stack([gx.ravel(),gy.ravel()]); q=q[~shapely.contains_xy(land,q)]; Wp=np.column_stack([q,0*q[:,0]])
        reg0=np.zeros(len(X),int); reg0[m.a]=m.reg
    for it in range(maxstep+1):
        A=m.areas(X[:,:dim]); er=errors(A,T); hist.append((er.mean(),er.max()))
        if (er.mean()<np.log2(1+mean_tol) and er.max()<np.log2(1+max_tol)) or it==maxstep: break
        la=np.log(np.maximum(A,1e-3*T))
        if gain and last is not None:   # measured response of the area to the requested rate
            ok=np.abs(e)>.02; g[ok]=np.clip(g[ok]*np.clip(e[ok]/np.where(np.abs(la-last)[ok]<1e-6,1e-6*np.sign(e[ok]),(la-last)[ok]),.5,2),.5,8)
        last=la; e=np.log(T)-la; r=np.clip(e*(g if gain else 1),-dmax,dmax); e=np.clip(e,-dmax,dmax); w=S@r
        def vel(Y):
            V=F(Y*st,w)
            if water:
                d,j=cKDTree(Y[coast]).query(Wp); rate=r[reg0[coast]][j]*np.exp(-(d/water)**2)*h*h
                for k in range(0,len(Y),4000): 
                    df=Y[k:k+4000,None,:2]-Wp[None,:,:2]; V[k:k+4000,:2]+=np.einsum("ijk,j,ij->ik",df,rate,1/((df**2).sum(2)+h*h))/TAU
            V=V*st if D!=(1.,1.) else V
            return V if mod is None else mod(Y,V,Y[coast])
        k1=vel(X); X=X+vel(X+.5*k1)
        if sph: X/=np.linalg.norm(X,axis=1)[:,None]
    return X[:,:dim]*sc,np.array(hist)
def ring_polys(m,X):
    import shapely; from view import rings; out=[]
    for r in range(m.n):
        out+= [shapely.make_valid(shapely.Polygon(q[:,:2])) for q in rings(m,X,r) if len(q)>2]
    return out
def decay(L,fl): 
    def f(Y,V,C): d=cKDTree(C).query(Y)[0]; return V*(fl+(1-fl)*np.clip(d/L,0,1))[:,None]
    return f
def normal_decay(L,fl):
    def f(Y,V,C):
        # direction across the coast: fitted to the nearest coast points
        t=cKDTree(C); d=t.query(Y)[0]; j=t.query(Y,k=12)[1]; q=C[j]-C[j].mean(1,keepdims=True); M=np.einsum("nki,nkj->nij",q,q)[:,:2,:2]; n=np.linalg.eigh(M)[1][:,:,0]; vn=(V[:,:2]*n).sum(1)
        k=fl+(1-fl)*(1-np.exp(-d/L)); W=V.copy(); W[:,:2]-=((1-k)*vn)[:,None]*n; return W
    return f
def tensor(th,a,b):
    c,s=np.cos(th),np.sin(th); R_=np.array([[c,-s],[s,c]]); M=np.eye(3); M[:2,:2]=R_@np.diag([a,b])@R_.T
    return lambda Y,V,C: V@M.T
def mult(Y,V,C): return V*(.6+.8*(Y[:,0]-Y[:,0].min())/np.ptp(Y[:,0]))[:,None]
if __name__=="__main__":
    s=load_us_census(population=True); m=read(s,False); v=s.Population.to_numpy(float); km=np.ptp(m.points)/1e3; P=lambda e:(2**e-1)*100
    cases={"none":{}, "decay 100 km, floor 0.2":dict(mod=decay(100/km,.2)),"decay 300 km, floor 0":dict(mod=decay(300/km,0.)),"normal decay 100 km, floor 0.2":dict(mod=normal_decay(100/km,.2)),"tensor 30 deg 2/0.5":dict(mod=tensor(np.pi/6,2.,.5)),"multiplicative 0.6..1.4":dict(mod=mult),"Dx=2 Dy=0.5":dict(D=(2.,.5)),"smooth 25 km":dict(soft=25/np.sqrt(m.areas().mean())*1e3),"density into the water 200 km":dict(water=200/km)}
    for n,k in cases.items():
        if n.startswith(("none","decay")): continue
        for gain in (True,False):
            if n=="none" and gain or (k.get("water") and not gain): continue
            t=time.time(); Y,h=flowmod(m,v,gain=gain,**k); np.save("mod_%s.npy"%n.split(" ")[0],Y); print(n,"gain" if gain else "plain loop","%.1fs"%(time.time()-t),"steps",len(h)-1,"mean/max %.2f/%.1f"%tuple(P(h[-1])),"crossings",valid(m,Y),"width %.0f km"%(np.ptp(Y[:,0])/1e3),flush=True)
