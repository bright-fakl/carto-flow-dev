import warnings; warnings.filterwarnings("ignore")
import time, numpy as np, shapely
from model import *
from carto_flow.data import *
W=load_world()
def valid(m,Y):  # crossings of the output edges, tested in the chart; count of invalid regions through lon/lat is seam-prone, so use a crossing test in 3D
    from scipy.spatial import cKDTree
    a,b=Y[m.lo],Y[m.hi]; M=(a+b)/2; L=np.linalg.norm(a-b,axis=1); t=cKDTree(M); c=0; bad=[]
    for i,js in enumerate(t.query_ball_point(M,L/2+min(L.max(),np.quantile(L,.999))/2)):
        js=np.array([j for j in js if j>i and len({m.lo[i],m.hi[i],m.lo[j],m.hi[j]})==4],int)
        if not len(js): continue
        n=M[i] if m.sphere else None
        def side(p,q,r):
            if m.sphere: return np.einsum("...i,...i",np.cross(q-p,r-p),p)
            return np.cross(q-p,r-p)
        A,B=a[i][None],b[i][None]; C,D=a[js],b[js]
        A=np.broadcast_to(A,C.shape); B=np.broadcast_to(B,C.shape)
        x=(side(A,B,C)*side(A,B,D)<0)&(side(C,D,A)*side(C,D,B)<0)
        bad+= [(i,j) for j in js[x]]
    valid.bad=bad; return len(bad)
if __name__=="__main__":
    for lab,w in (("all",W),("no Antarctica",W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True))):
        for L in (None,50e3):
            g=w.copy()
            if L: g["geometry"]=shapely.segmentize(np.asarray(w.geometry),L/111e3)
            m=read(g,True); v=g.pop_est.to_numpy(float)
            for d in (.3,.6):
                t=time.time(); Y,h,_=flow(m,v,dmax=d); t=time.time()-t; T=v/v.sum()*m.areas().sum(); r=m.areas(Y)/np.maximum(T,1e-3*T.mean()); i=np.argsort(-np.abs(r-1))[:4]
                print(lab,L,"dmax",d,len(m.points),"steps",len(h)-1,"%.1fs"%t,(h[-1]*100).round(3),[(g.name[j],round(r[j],3)) for j in i],"crossings",valid(m,Y))
