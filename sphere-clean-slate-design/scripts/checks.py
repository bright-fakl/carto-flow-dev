import warnings; warnings.filterwarnings("ignore")
import numpy as np, geopandas as gpd
from view import *; from scipy.spatial.transform import Rotation as Ro
from carto_flow.data import *
W=load_world(); m=read(W,True); A=m.areas(); v=W.pop_est.to_numpy(float); T=v/v.sum()*A.sum(); f=T<1e-3*A.mean(); print("on the floor",list(W.name[f]),"floor km2",1e-3*A.mean()*R*R/1e6)
Y=np.load("world.npy"); r=m.areas(Y)/T; print("true max err without floored",np.abs(r-1)[~f].max()*100)
c=load_us_census(population=True,level="county"); vc=c.Population.to_numpy(float); a=c.area.to_numpy(); print("counties on floor",(vc/vc.sum()*a.sum()<1e-3*a.mean()).sum())
mx=[];ok=[]
for s in range(20):
    Q=Ro.random(random_state=s).as_matrix(); r=Map(True,m.points@Q.T,m.a,m.b,m.reg,m.n); g=gpd.GeoDataFrame(geometry=lonlat_view(r),crs=4326); mx.append(np.abs(read(g,True).areas()/A-1).max()); ok.append(g.is_valid.all())
print("20 rotations max",max(mx),"valid",sum(ok))
