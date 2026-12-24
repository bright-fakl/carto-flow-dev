"""how much does the compaction of Africa-Europe-Asia depend on the center of its flat view?"""
from landmass_views import *
def edges(m,L,k,c):
    XY=laea(m.points,c); out={}
    for r in np.unique(m.reg[L==k]):
        s=(L==k)&(m.reg==r); out[int(r)]=shapely.build_area(shapely.multilinestrings(np.stack([XY[m.a[s]],XY[m.b[s]]],1)))
    return out
m=read(W,True); L,k,cnt=comp(m); q=np.argmax(np.bincount(L)); pts=m.points[np.unique(m.a[L==q])]; c0=pts.mean(0); c0/=np.linalg.norm(c0)
def turn(c,deg,az):
    e=np.cross([0,0,1.],c); e/=np.linalg.norm(e); n=np.cross(c,e); d=np.cos(az)*n+np.sin(az)*e; return np.cos(np.radians(deg))*c+np.sin(np.radians(deg))*d
res={}
for lab,c in (("center",c0),("0.01 deg",turn(c0,.01,0)),("1 deg",turn(c0,1,0)),("5 deg",turn(c0,5,0)),("20 deg",turn(c0,20,0))):
    g=edges(m,L,q,c); G=list(g.values()); a=np.array([x.area for x in G]); far=np.degrees(np.arccos(np.clip(pts@c,-1,1))).max(); t=time.perf_counter(); r=compact(G,a,.3,1.,1.,.05,False,0.); t=time.perf_counter()-t; o=np.asarray(r.geometries,object)
    ce=lambda gs: back(shapely.get_coordinates(shapely.centroid(np.asarray(gs,object))),c); C=ce(o); res[lab]=C; mv=2*np.arcsin(np.linalg.norm(C-ce(G),axis=1)/2)*RE/1e3
    d=2*np.arcsin(np.linalg.norm(C-res["center"],axis=1)/2)*RE/1e3
    print(lab,"far %.0f"%far,"%.1fs"%t,"zero areas",(a==0).sum(),"max area err %.1e"%np.abs(shapely.area(o)/a-1).max(),"invalid",(~shapely.is_valid(o)).sum(),"overlap %.1e"%(shapely.area(o).sum()/shapely.union_all(o).area-1),"moved by compaction median %.0f max %.0f km; differs from first median %.0f max %.0f km"%(np.median(mv),mv.max(),np.median(d),d.max()),flush=True)
