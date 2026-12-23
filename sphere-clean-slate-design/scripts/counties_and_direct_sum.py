import warnings; warnings.filterwarnings("ignore")
import time, numpy as np, shapely
from landmass import *; from crossings import valid
from scipy.spatial.transform import Rotation as Ro
from carto_flow.data import *
from carto_flow import create_flow_cartogram, MorphOptions
c=load_us_census(population=True,level="county"); vc=c.Population.to_numpy(float)
for sph in (True,False):
    mc=read(c,sph); t=time.time(); y,h,_=flow(mc,vc,dmax=.6,theta=.35); t=time.time()-t; print("counties plain", "sphere" if sph else "plane",len(mc.points),"steps",len(h)-1,"%.1fs"%t,"err mean/max %",h[-1]*100, "crossings",valid(mc,y),flush=True); np.save("county%d.npy"%sph,y)
for G in (1024,2048):
    t=time.time(); o=create_flow_cartogram(c,"Population",options=MorphOptions(grid=G)); t=time.time()-t
    a0=read(c,False).areas(); a1=read(o.to_geodataframe(),False).areas(); T=np.maximum(vc/vc.sum()*a0.sum(),1e-3*a0.mean()); r=np.abs(a1/T-1)*100; print("today",G,"%.1fs"%t,o.status,"mean %.2f median %.2f max %.0f"%(r.mean(),np.median(r),r.max()),"invalid",len(o.invalid_regions),flush=True)
W=load_world(); m=read(W,True); v=W.pop_est.to_numpy(float)
b,_,_=flow2(m,v,near=.15,theta=1e-6)
for s in range(2):
    Q=Ro.random(random_state=s).as_matrix(); r=Map(True,m.points@Q.T,m.a,m.b,m.reg,m.n); y,_,_=flow2(r,v,near=.15,theta=1e-6); d=np.linalg.norm(y@Q-b,axis=1)*R/1e3; print("rotation direct sum: km median %.3g p99 %.3g max %.3g"%(np.median(d),np.quantile(d,.99),d.max()),flush=True)
