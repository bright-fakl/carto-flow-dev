"""flow2 with passengers in the water, pre-scaling, and landmass motion blended into the water."""
import numpy as np, inspect, landmass
from landmass import *
src=inspect.getsource(landmass.flow2)
src=src.replace("def flow2(m,values,","def flow3(m,values,pas=None,reach=.05,stop=None,")
src=src.replace("    nc,lab=pieces(m); el","    if pas is not None: X=np.vstack([X,(pas if sph else np.column_stack([pas,0*pas[:,0]]))/sc])\n    nb=len(m.points); nc,lab=pieces(m); el",1)
src=src.replace("X[:,:dim]","X[:nb,:dim]").replace("cKDTree(X); dd,jj=tr.query(X,k=24)","cKDTree(X[:nb]); dd,jj=tr.query(X[:nb],k=24)")
src=src.replace("            for c in range(nc):\n                i,j=pl[c],elc[c]; y=Y[i]","            Mo=[]\n            for c in range(nc):\n                i,j=pl[c],elc[c]; y=Y[i]",1)
src=src.replace("            return out\n","""                Mo.append((cen,om if sph else rigid))
            if pas is not None:
                Z=Y[nb:]; num=np.zeros_like(Z); den=np.full(len(Z),1/reach**2)
                for c in range(nc):
                    d=cKDTree(Y[pl[c]]).query(Z,distance_upper_bound=6*reach)[0]; k=np.flatnonzero(d<6*reach)
                    if not len(k): continue
                    z=Z[k]; j=elc[c]; a,b=Y[m.lo[j]],Y[m.hi[j]]; cen,ri=Mo[c]
                    inner=tree_velocity(z,a,b,wi[j],sph,theta) if np.abs(wi[j]).max()>1e-12 else 0*z
                    if sph: co=z@cen; s=D[c]*(co[:,None]*z-cen)/(1+co)[:,None]; rg=np.cross(ri,z)
                    else: s=D[c]*(z-cen)/2; rg=ri
                    dl_=np.where(inside(c,k),0,d[k]); q=1/np.maximum(dl_,1e-9)**2*np.maximum(1-dl_/(6*reach),0); num[k]+=q[:,None]*(lam[c]*(s+rg+inner-V[nb+k])); den[k]+=q
                out[nb:]=V[nb:]+num/den[:,None]
            return out
""",1)
src=src.replace("return X[:nb,:dim]*sc,","flow3.pas=X[nb:]*sc; return X[:nb,:dim]*sc,")
src=src.replace("err=np.abs(A/T-1);","err=np.abs(A/T-1);",1).replace("inside(c,k)","(home[k]==c)").replace("    def ret(Y)","    home=flow3.home if pas is not None else None\n    def ret(Y)",1)
exec(src)
