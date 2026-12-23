import warnings; warnings.filterwarnings("ignore")
import numpy as np, shapely
from view import *; from carto_flow.data import *
from scipy.spatial.transform import Rotation as Ro
W=load_world(); m=read(W,True)
def chart(P,c):
    e=np.cross([0,0,1.],c); e/=np.linalg.norm(e); n=np.cross(c,e); return P@e/(P@c),P@n/(P@c),(e,n)
def planar(r,P,c):
    return polygons([np.column_stack(chart(q,c)[:2]) for q in rings(m,P,r)])
def sph_area(g,c,en):
    tot=0
    for r in shapely.get_rings(shapely.get_parts(shapely.orient_polygons(g))):
        x=shapely.get_coordinates(r)[:-1]; p=c+x[:,:1]*en[0]+x[:,1:]*en[1]; p/=np.linalg.norm(p,axis=1)[:,None]; k=len(p); tot+=Map(True,p,np.arange(k),np.roll(np.arange(k),-1),np.zeros(k,int),1).areas()[0]*1.0
    return tot
for name in ("Brazil","Russia","China","Antarctica"):
    r=list(W.name).index(name); P=m.points; pts=P[np.unique(m.a[m.reg==r])]; c=pts.mean(0); c/=np.linalg.norm(c); Q=Ro.from_rotvec(.06*np.array([.3,.5,.8])).as_matrix()
    A,B=planar(r,P,c),planar(r,P@Q.T,c); en=chart(pts,c)[2]
    i,u=shapely.intersection(A,B),shapely.union(A,B); a,b=sph_area(A,c,en),sph_area(B,c,en)
    print(name,"farthest vertex deg %.0f"%np.degrees(np.arccos((pts@c).min())),"area(A)=area(B) rel %.0e"%(a/b-1),"A∩B + A∪B = A + B rel %.0e"%((sph_area(i,c,en)+sph_area(u,c,en))/(a+b)-1), "vs model %.0e"%(a/m.areas()[r]-1))
