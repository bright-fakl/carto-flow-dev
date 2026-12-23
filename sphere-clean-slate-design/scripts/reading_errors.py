"""Reading: how many support points the edges need, and how large the errors are without them."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, shapely, pyproj, time
from model import *
from carto_flow.data import *
G=pyproj.Geod(ellps="WGS84")
def need(xy0,xy1,to_ll,tol):
    """support points per edge so that the drawn (straight in the input) edge is within tol metres of a great circle chain"""
    k=np.ones(len(xy0),int)
    def dev(a,b):
        mid=lonlat_to_unit(to_ll((a+b)/2)); A,B=lonlat_to_unit(to_ll(a)),lonlat_to_unit(to_ll(b)); n=np.cross(A,B); L=np.linalg.norm(n,axis=1); return np.where(L>1e-14,np.abs(np.einsum("ij,ij->i",mid,n))/np.maximum(L,1e-14),0)*R
    d=dev(xy0,xy1); n=np.maximum(1,np.ceil(np.sqrt(d/tol))).astype(int); return d,n-1
def edges(gdf):
    r=shapely.get_rings(shapely.get_parts(np.asarray(gdf.geometry))); xy,i=shapely.get_coordinates(r,return_index=True); k=i[1:]==i[:-1]; return xy[:-1][k],xy[1:][k]
W=load_world(); s=load_us_census(population=True); c=load_us_census(population=True,level="county"); u=load_us_states()
from carto_flow.data import load_us_states
for lab,g in (("world 110m",W),("us_states",u),("census states",s),("counties",c)):
    a,b=edges(g); T=None if g.crs.is_geographic else pyproj.Transformer.from_crs(g.crs,4326,always_xy=True)
    f=(lambda x:x) if T is None else (lambda x:np.column_stack(T.transform(*x.T)))
    if T is None: k=~((np.abs(a[:,0])==180)&(a[:,0]==b[:,0]))&~((np.abs(a[:,1])==90)&(a[:,1]==b[:,1])); a,b=a[k],b[k]
    A,B=f(a),f(b); L=G.inv(A[:,0],A[:,1],B[:,0],B[:,1])[2]
    P,Q=lonlat_to_unit(A),lonlat_to_unit(B); gl=np.array(G.fwd(A[:,0],A[:,1],G.inv(A[:,0],A[:,1],B[:,0],B[:,1])[0],L/2)[:2]).T
    n=np.cross(P,Q); nn=np.linalg.norm(n,axis=1); ge=np.where(nn>1e-13,np.abs(np.einsum("ij,ij->i",lonlat_to_unit(gl),n))/np.maximum(nn,1e-13),0)*R
    print(lab,g.crs.name[:12],"edges",len(a),"length km median %.1f max %.0f"%(np.median(L)/1e3,L.max()/1e3),"deviation from great circle: max %.0f m"%need(a,b,f,1)[0].max(),{t:int(need(a,b,f,t)[1].sum()) for t in (10,100,1000)},"ellipsoid geodesic vs great circle max %.2f m"%ge.max())
from carto_flow.geo_utils import geodesic_area
for lab,g in (("world",W),("counties",c)):
    m=read(g,True); A=m.areas()*R*R; B=np.array([abs(G.geometry_area_perimeter(x)[0]) for x in (g if g.crs.is_geographic else g.to_crs(4326)).geometry]); r=np.abs(A/B-1); i=np.argsort(-r)[:3]; print(lab,"area vs geodesic area on ellipsoid: rel max %.1e median %.1e"%(r.max(),np.median(r)),[(g.iloc[j,0],r[j]) for j in i])
print("Antarctica km2",read(W[W.name=="Antarctica"],True).areas()*R*R/1e6)
# precision: a 100 m square on the unit sphere
for size in (1e4,100.,1.):
    q=np.array([[0,0],[1,0],[1,1],[0,1]])*size/R; c0=lonlat_to_unit(np.array([[11.3,47.7]]))[0]; e=np.cross([0,0,1],c0); e/=np.linalg.norm(e); n=np.cross(c0,e)
    p=c0+q[:,:1]*e+q[:,1:]*n; p/=np.linalg.norm(p,axis=1)[:,None]; mm=Map(True,p,np.arange(4),np.roll(np.arange(4),-1),np.zeros(4,int),1); print("square",size,"m: relative area error %.1e"%(mm.areas()[0]*R*R/size**2-1))
