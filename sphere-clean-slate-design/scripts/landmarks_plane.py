"""Landmarks carried by the plain flow: points inside regions, far at sea, and lines."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, shapely, time
from quick import *; from modulators import ring_polys; from view import rings, polygons
from carto_flow.data import *
from carto_flow import create_flow_cartogram, MorphOptions
import geopandas as gpd
s=load_us_census(population=True); m=read(s,False); v=s.Population.to_numpy(float); G=np.asarray(s.geometry); shapely.prepare(G); rng=np.random.default_rng(0)
def uniform(g,n):
    b=g.bounds; o=np.empty((0,2))
    while len(o)<n: p=rng.uniform(b[:2],b[2:],(4*n,2)); o=np.vstack([o,p[shapely.contains_xy(g,p)]])
    return o[:n]
pts=np.vstack([uniform(g,400) for g in G]); reg=np.repeat(np.arange(len(G)),400)
b=s.total_bounds; sea=np.array([[b[2]+1e6,b[1]],[b[0]-3e6,b[3]],[b[2]+3e7,b[1]]])
line=np.column_stack([np.linspace(b[0]-3e5,b[2]+3e5,2000),np.linspace(b[1]+8e5,b[3]-9e5,2000)])
extra=np.vstack([pts,sea,line]); n=len(m.points)
for dm in (1.,.3):
    Y,h,_=quick(m,v,dmax=dm,theta=.35,mean_tol=1e-3,max_tol=2e-3,passengers=extra); H=[polygons(rings(m,Y[:n],r)) for r in range(m.n)]
    q=Y[n:n+len(pts)]; [shapely.prepare(x) for x in H]; inside=np.array([shapely.contains_xy(H[r],q[reg==r]).sum() for r in range(m.n)]); print("dmax",dm,"steps",len(h)-1,"landmarks still in their region",inside.sum(),"of",len(pts))
    L=Y[n+len(pts)+3:]; d0=np.linalg.norm(np.diff(line,axis=0),axis=1); d1=np.linalg.norm(np.diff(L,axis=0),axis=1); r=d1/d0; print("line: spacing ratio min %.2f max %.2f, largest jump between neighbours %.2f"%(r.min(),r.max(),np.abs(np.diff(np.log(r))).max()),"far points moved km",(np.linalg.norm(Y[n+len(pts):n+len(pts)+3]-sea,axis=1)/1e3).round(1))
def crowd(P,H):
    """share of landmarks in the outer 20 % of the area of a region (1 = uniform), growing and shrinking regions apart"""
    out=[]
    for r in range(len(H)):
        g=H[r]; lo,hi=0,np.sqrt(g.area)/2
        for _ in range(30):
            mid=(lo+hi)/2
            if g.buffer(-mid).area>.8*g.area: lo=mid
            else: hi=mid
        p=P[reg==r]; p=p[shapely.contains_xy(g,p)]; out.append((shapely.distance(shapely.points(p),g.boundary)<lo).mean()/.2)
    return np.array(out)
A0=m.areas(); g=v/v.sum()*A0.sum()/A0; ex,sh=g>1.5,g<.67; o0=crowd(pts,G); o1=crowd(q,H)
print("outer band density, input: grow %.2f shrink %.2f; prototype: grow %.2f shrink %.2f"%(o0[ex].mean(),o0[sh].mean(),o1[ex].mean(),o1[sh].mean()),"n",ex.sum(),sh.sum())
for grid in (256,1024):
    c=create_flow_cartogram(s,"Population",landmarks={"p":gpd.GeoDataFrame(geometry=gpd.points_from_xy(*pts.T),crs=s.crs)},options=MorphOptions(grid=grid,show_progress=False,mean_tol=.01,max_tol=.02))
    P=shapely.get_coordinates(np.asarray(c.get_landmarks()["p"].geometry)); H2=np.asarray(c.to_geodataframe().geometry); o2=crowd(P,[shapely.make_valid(x) for x in H2]); ins=sum(shapely.contains_xy(shapely.make_valid(H2[r]),P[reg==r]).sum() for r in range(m.n)); print("library grid",grid,"grow %.2f shrink %.2f"%(o2[ex].mean(),o2[sh].mean()),"in region",ins)
np.savez("land1.npz",pts=pts,q=q,reg=reg,line=line,L=L,Y=Y[:n],P=P)
