"""World on the sphere with landmass motion: points on land and routes over water."""
import warnings; warnings.filterwarnings("ignore")
import time, numpy as np, shapely, geopandas as gpd
import landmass_passengers as F; from landmass_passengers import *; from view import *
from carto_flow.data import *
W=load_world(); m=read(W,True); v=W.pop_est.to_numpy(float); nc,lab=pieces(m)
def gc(a,b,n):
    A,B=lonlat_to_unit(np.array([a,b],float)); w=np.arccos(A@B); t=np.linspace(0,1,n)[:,None]; return (np.sin((1-t)*w)*A+np.sin(t*w)*B)/np.sin(w)
routes={"London-New York":gc((0,51.5),(-74,40.7),600),"Anchorage-Tokyo":gc((-150,61),(139.7,35.7),600),"Lima-Sydney":gc((-77,-12),(151,-33.9),900),"Paris-London":gc((2.3,48.9),(-.1,51.5),200),"over the north pole":gc((-100,50),(85,60),600)}
rng=np.random.default_rng(1); z=rng.uniform(-1,1,20000); a=rng.uniform(0,TAU,20000); P=np.column_stack([np.sqrt(1-z*z)*np.cos(a),np.sqrt(1-z*z)*np.sin(a),z])
pas=np.vstack([P,*routes.values()]); polys=lonlat_view(m); tree=shapely.STRtree(polys); ll=unit_to_lonlat(pas); i,j=tree.query(shapely.points(ll),predicate="within"); own=np.full(len(pas),-1); own[i]=j
# landmass of every point on land: the part it lies in
from scipy.spatial import cKDTree
home=np.full(len(pas),-1); parts=[shapely.get_parts(p) for p in polys]
for k in np.flatnonzero(own>=0):
    for g in parts[own[k]]:
        if g.covers(shapely.points(*ll[k])):
            c=lonlat_to_unit(shapely.get_coordinates(g)); d,q=cKDTree(m.points).query(c); home[k]=np.bincount(lab[q[d<1e-6]]).argmax(); break
F.flow3.__globals__["flow3"].home=home; t=time.time(); Y,h,_=F.flow3(m,v,pas=pas); t=time.time()-t; Q=F.flow3.__globals__["flow3"].pas; print("%.1fs"%t,"steps",len(h)-1,"max err %",h[-1][1]*100)
out=lonlat_view(m,Y); l2=unit_to_lonlat(Q); i,j=shapely.STRtree(out).query(shapely.points(l2),predicate="within"); o2=np.full(len(pas),-1); o2[i]=j; land=own>=0; n=len(P); L=land[:n]
small=np.isin(own,[k for k in range(len(W)) if W.name[k] in("Antarctica",)])[:n]
print("points on land",L.sum(),"in the same region after",(own[:n]==o2[:n])[L].sum(),"now in water",((o2[:n]<0)&L).sum(),"another region",((o2[:n]>=0)&(o2[:n]!=own[:n])&L).sum(),"| points at sea",(~L).sum(),"now on land",((o2[:n]>=0)&~L).sum())
k=n
for name,r in routes.items():
    q=Q[k:k+len(r)]; k+=len(r); d=np.linalg.norm(np.diff(q,axis=0),axis=1)/np.linalg.norm(np.diff(r,axis=0),axis=1); print(name,"spacing ratio min %.2f median %.2f max %.1f"%(d.min(),np.median(d),d.max()))
np.savez("land2.npz",Y=Y,Q=Q,pas=pas,n=n)
