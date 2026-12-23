import warnings; warnings.filterwarnings("ignore")
import numpy as np, geopandas as gpd, shapely
from view import *; from scipy.spatial.transform import Rotation as Ro
from carto_flow.data import *
W=load_world(); m=read(W,True); A=m.areas()
for lab,Q in [("as is",np.eye(3))]+[("rotated %d"%s,Ro.random(random_state=s).as_matrix()) for s in range(20)]:
    r=Map(True,m.points@Q.T,m.a,m.b,m.reg,m.n); g=gpd.GeoDataFrame(geometry=lonlat_view(r),crs=4326); b=read(g,True); d=np.abs(b.areas()/A-1); i=np.argmax(d)
    if lab in("as is",) or d.max()>1e-9 or lab.endswith(("0","1")): print(lab,"write+read back: max rel area change %.1e (%s)"%(d.max(),W.name[i]),"all valid",g.is_valid.all())
c=load_us_census(population=True,level="county"); mc=read(c,True); a=mc.areas()*R*R; print("counties vs Albers area max rel %.1e"%np.abs(a/c.area-1).max())
# straight chart: great circles are straight lines in the gnomonic projection, so a planar library does the boolean operation
def faces():
    for ax in range(3):
        for s in (1,-1):
            c=np.zeros(3); c[ax]=s; e=np.roll(c,1); yield c,e,np.cross(c,e)
print("ok")
