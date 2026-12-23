import warnings; warnings.filterwarnings("ignore")
import time, numpy as np, pyproj, shapely, sys
from landmass import *; from crossings import valid
from scipy.spatial.transform import Rotation as Ro
from carto_flow.data import *
W=load_world(); m=read(W,True); v=W.pop_est.to_numpy(float); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
# rotation: put the poles somewhere else, compute, rotate back
base,_,_=flow2(m,v,near=.15); 
for th in (.35,.2):
    b,_,_=flow2(m,v,near=.15,theta=th); d=[]
    for s in range(3):
        Q=Ro.random(random_state=s).as_matrix(); r=Map(True,m.points@Q.T,m.a,m.b,m.reg,m.n); y,_,_=flow2(r,v,near=.15,theta=th); d.append(np.linalg.norm(y@Q-b,axis=1))
    d=np.array(d)*R/1e3; print("rotation: difference km median %.3g  max %.3g  theta %s"%(np.median(d),d.max(),th),flush=True)
# single direct solve: rotation error of the formula itself
wj=m.jumps(np.log(v/v.sum()*m.areas().sum()/m.areas())); V=direct(m.points,m.points[m.lo],m.points[m.hi],wj,True); Q=Ro.random(random_state=9).as_matrix(); P=m.points@Q.T
print("one velocity evaluation, rotated and back: rel diff",np.abs(direct(P,P[m.lo],P[m.hi],wj,True)@Q-V).max()/np.abs(V).max())
# states: sphere against plane
s=load_us_census(population=True); ms=read(s,True); mp=read(s,False); vs=s.Population.to_numpy(float)
ys,h1,_=flow2(ms,vs); yp,h2,_=flow2(mp,vs); print("states sphere/plane steps",len(h1)-1,len(h2)-1,h1[-1]*100,h2[-1]*100,len(ms.points),len(mp.points))
from scipy.spatial import cKDTree
T=pyproj.Transformer.from_crs(4326,s.crs,always_xy=True)
start=np.column_stack(T.transform(*unit_to_lonlat(ms.points).T)); d0,i=cKDTree(mp.points).query(start); q=np.column_stack(T.transform(*unit_to_lonlat(ys).T)); dd=np.linalg.norm(q-yp[i],axis=1)
print("reading match m",d0.max(),"sphere vs plane result: km median %.2f p95 %.2f max %.2f"%tuple(np.r_[np.median(dd),np.quantile(dd,.95),dd.max()]/1e3), "map width km",np.ptp(mp.points[:,0])/1e3, "median displacement km",np.median(np.linalg.norm(yp-mp.points,axis=1))/1e3)
np.savez("states.npz",ys=ys,yp=yp,q=q)
c=load_us_census(population=True,level="county"); print("counties",len(c),shapely.get_num_coordinates(c.geometry).sum(),c.crs.name)
for sph in (True,False):
    mc=read(c,sph); vc=c.Population.to_numpy(float); t=time.time(); y,h,_=flow2(mc,vc); t=time.time()-t; print("counties sphere" if sph else "counties plane",len(mc.points),"steps",len(h)-1,"%.1fs"%t,"err mean/max %",h[-1]*100, "crossings",valid(mc,y),flush=True)
    np.save("county%d.npy"%sph,y)
