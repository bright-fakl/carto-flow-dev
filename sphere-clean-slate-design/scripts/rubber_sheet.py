"""The rubber sheet of Dougenik, Chrisman and Niemeyer (1985): every region acts as a circle around its centroid."""
import warnings; warnings.filterwarnings("ignore")
import time, sys, numpy as np
from numba import njit, prange
from quick import *; from overlap_measures import summary
from carto_flow.data import *
@njit(fastmath=True, parallel=True, cache=True)
def push(P,C,R,M,f):
    O=P.copy()
    for i in prange(len(P)):
        dx=dy=0.
        for j in range(len(C)):
            x,y=P[i,0]-C[j,0],P[i,1]-C[j,1]; d=np.sqrt(x*x+y*y)+1e-300
            g=M[j]*R[j]/d if d>R[j] else M[j]*(d/R[j])**2*(4-3*d/R[j])
            dx+=g*x/d; dy+=g*y/d
        O[i,0]+=f*dx; O[i,1]+=f*dy
    return O
def dcn(m,v,n=60,mean_tol=.05,max_tol=.1):
    X=m.points.copy(); A=m.areas(); T=v/v.sum()*A.sum(); h=[]
    for it in range(n+1):
        a,b=X[m.a],X[m.b]; cr=a[:,0]*b[:,1]-a[:,1]*b[:,0]; A=np.bincount(m.reg,cr,m.n)/2; C=np.stack([np.bincount(m.reg,(a[:,k]+b[:,k])*cr,m.n)/(6*A) for k in (0,1)],1); er=errors(A,T); h.append((er.mean(),er.max()))
        if (er.mean()<np.log2(1+mean_tol) and er.max()<np.log2(1+max_tol)) or it==n: break
        A=np.maximum(A,1e-9*T); q=np.maximum(A,T)/np.minimum(A,T); X=push(X,C,np.sqrt(A/np.pi),np.sqrt(T/np.pi)-np.sqrt(A/np.pi),1/(1+q.mean()-0*1))
    return X,np.array(h)
P=lambda e:(2**e-1)*100
if __name__=="__main__":
    from repair_runs import data
    D=data(); D["counties"]=(load_us_census(population=True,level="county"),"Population",False)
    for lab,(g,val,sph) in D.items():
        m=read(g.to_crs("EPSG:8857") if sph else g,False); v=g[val].to_numpy(float)
        for n in ((60,400) if lab!="counties" else (60,)):
            dcn(m,v,1); t=time.perf_counter(); Y,h=dcn(m,v,n); t=time.perf_counter()-t; print("rubber sheet",lab,"%.2fs"%t,"iterations",len(h)-1,"mean/max %.2f/%.1f"%tuple(P(h[-1])),"crossings %d regions %d overlap %.4f%%"%summary(m,Y),flush=True)
