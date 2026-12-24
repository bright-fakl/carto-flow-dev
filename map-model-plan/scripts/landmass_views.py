"""compaction of the world: input from shared points, one equal-area view per landmass, without the 1 m grid"""
from landmasses import *; from pyproj import Proj
from carto_flow.compaction.mesh import build_mesh
from carto_flow.compaction.engine import compact
def laea(P,c):
    c=c/np.linalg.norm(c); e=np.cross([0,0,1.],c); e/=np.linalg.norm(e); n=np.cross(c,e); k=np.sqrt(2/(1+P@c)); return RE*np.column_stack([k*(P@e),k*(P@n)])
def back(xy,c):
    c=c/np.linalg.norm(c); e=np.cross([0,0,1.],c); e/=np.linalg.norm(e); n=np.cross(c,e); q=xy/RE; r2=(q**2).sum(1); f=np.sqrt(1-r2/4); return np.outer(1-r2/2,c)+(q[:,:1]*f[:,None])*e+(q[:,1:]*f[:,None])*n
def polys(m,L,k,c):
    """one geometry per region of landmass k in the local view, from the point ids"""
    XY=laea(m.points,c); out={}
    for r in np.unique(m.reg[L==k]):
        s=(L==k)&(m.reg==r); nx={}; 
        for a,b in zip(m.a[s],m.b[s]): nx.setdefault(a,[]).append(b)
        rings=[]
        while nx:
            a0=next(iter(nx)); ring=[a0]; a=a0
            while True:
                b=nx[a].pop(); 
                if not nx[a]: del nx[a]
                if b==a0: break
                ring.append(b); a=b
            rings.append(XY[ring])
        out[int(r)]=shapely.build_area(shapely.geometrycollections([shapely.linestrings(np.vstack([q,q[:1]])) for q in rings if len(q)>2]))
    return out
if __name__=="__main__":
    m=read(W,True); L,k,cnt=comp(m); mid=.5*(m.points[m.a]+m.points[m.b]); A=m.areas()
    big=np.argsort(-np.bincount(L))[:6]
    for q in big:
        pts=m.points[np.unique(m.a[L==q])]; c=pts.mean(0); c/=np.linalg.norm(c); far=np.degrees(np.arccos(np.clip(pts@c,-1,1))).max()
        g=polys(m,L,q,c); G=list(g.values()); t=time.perf_counter(); M=build_mesh(G); t=time.perf_counter()-t
        e=(L==q); shared=(cnt[m.inv[e]]==2).sum()//2
        print("landmass",[W.name[i] for i in list(g)[:3]],"regions",len(g),"farthest point %.0f deg, stretch there %.2f x %.2f"%(far,1/np.cos(np.radians(far/2)),np.cos(np.radians(far/2))),"invalid",sum(not x.is_valid for x in G),"area ratio %.6f"%(sum(x.area for x in G)/1e12),"mesh points",len(M.X),"arcs",len(M.arcs) if hasattr(M,"arcs") else "","build %.2f"%t,flush=True)
        if len(g)<3: continue
        a=np.array([x.area for x in G]); t=time.perf_counter(); r=compact(G,a,.3,1.,1.,.05,False,0.); t=time.perf_counter()-t; o=np.asarray(r.geometries,object); un=shapely.union_all(o).area; print("   compacted %.1f s, max area error %.4f%%, overlap %.2e, invalid %d"%(t,100*np.abs(shapely.area(o)/a-1).max(),shapely.area(o).sum()/un-1,(~shapely.is_valid(o)).sum()),flush=True)
        # round trip of positions through the view
        x=laea(m.points,c)[np.unique(m.a[e])]; print("   round trip %.1e"%np.abs(back(x,c)-m.points[np.unique(m.a[e])]).max())
