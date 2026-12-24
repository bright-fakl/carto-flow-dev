"""Exports to longitude and latitude with and without extra points, against the computed map (shortest-path edges)."""
from flow_common import *; from view import lonlat_view; from model import unit_to_lonlat; import geopandas as gpd
def sub(m,X,k,P0=None):
    """k[e] extra points on border edge e, evenly along the shortest path (straight in the plane); also on the input positions P0"""
    def put(X):
        a,b=np.repeat(X[m.lo],k,0),np.repeat(X[m.hi],k,0); t=j/(np.repeat(k,k)+1.)
        if not m.sphere: return np.vstack([X,a+t[:,None]*(b-a)])
        w=2*np.arcsin(np.clip(np.linalg.norm(a-b,axis=1)/2,0,1)); s=np.sin(w); s[s==0]=1; return np.vstack([X,(np.sin((1-t)*w)/s)[:,None]*a+(np.sin(t*w)/s)[:,None]*b])
    k=k.astype(int); st=np.cumsum(k)-k; j=np.arange(k.sum())-np.repeat(st,k)+1; n=len(X); A,B,R=[],[],[]
    ke=k[m.inv]; keep=ke==0; A.append(m.a[keep]); B.append(m.b[keep]); R.append(m.reg[keep])
    for q in np.flatnonzero(~keep):
        e=m.inv[q]; ids=n+st[e]+np.arange(k[e]); ids=ids if m.sg[q]>0 else ids[::-1]; c=np.r_[m.a[q],ids,m.b[q]]; A.append(c[:-1]); B.append(c[1:]); R.append(np.full(len(c)-1,m.reg[q]))
    Y=put(X); Q=Map(m.sphere,Y if P0 is None else put(P0),np.concatenate(A),np.concatenate(B),np.concatenate(R),m.n); return Q,Y
def arc(m,X): return 2*np.arcsin(np.clip(np.linalg.norm(X[m.lo]-X[m.hi],axis=1)/2,0,1))
def every(m,X,rad): return sub(m,X,(np.ceil(arc(m,X)/rad)-1).clip(0))
def segs(m,X):
    """border edges as straight lines in longitude and latitude, cut at 180 where the shortest path passes it; edge number of each"""
    a,b=unit_to_lonlat(X[m.lo]),unit_to_lonlat(X[m.hi]); d=b[:,0]-a[:,0]; c=np.abs(d)>180; L=[np.stack([a[~c],b[~c]],1)]; I=[np.flatnonzero(~c)]
    p,q=X[m.lo[c]],X[m.hi[c]]; t=p[:,1]/(p[:,1]-q[:,1]); x=p+t[:,None]*(q-p); y=unit_to_lonlat(x/np.linalg.norm(x,axis=1)[:,None])[:,1]
    for u,s in ((a[c],np.sign(a[c,0])),(b[c],np.sign(b[c,0]))): L.append(np.stack([u,np.column_stack([180*s,y])],1)); I.append(np.flatnonzero(c))
    return np.concatenate(L),np.concatenate(I)
def crossed(m,X):
    """crossing pairs of edges of the exported lines"""
    L,I=segs(m,X); g=shapely.linestrings(L); i,j=shapely.STRtree(g).query(g,predicate="crosses"); k=i<j; e=np.sort(np.column_stack([I[i[k]],I[j[k]]]),1); return np.unique(e,axis=0)
def regions(m,pairs):
    """regions whose own outline crosses itself; pairs of regions that overlap"""
    side=[set() for _ in range(m.ne)]
    for e,r in zip(m.inv,m.reg): side[e].add(int(r))
    bad=set()
    for a,b in pairs: bad|=side[a]&side[b]
    return bad
def deviation(m,X):
    """largest distance (km) of the straight longitude-latitude line of an edge from its shortest path, per edge"""
    a,b=unit_to_lonlat(X[m.lo]),unit_to_lonlat(X[m.hi]); d=(b[:,0]-a[:,0]+180)%360-180; n=np.cross(X[m.lo],X[m.hi]); l=np.linalg.norm(n,axis=1); n/=np.where(l>0,l,1)[:,None]; D=np.zeros(m.ne)
    for t in np.linspace(0,1,17)[1:-1]: D=np.maximum(D,np.abs(np.arcsin(np.clip(np.einsum("ij,ij->i",lonlat_to_unit(np.column_stack([a[:,0]+t*d,a[:,1]+t*(b[:,1]-a[:,1])])),n),-1,1)))*RE/1e3)
    return D
def flat(g):
    """polygons in longitude and latitude, straight edges, in the equal-area plane"""
    out=[]
    for q in g:
        q=shapely.segmentize(q,.1); q=shapely.transform(q,lambda c:np.column_stack([np.radians(c[:,0])*RE,lonlat_to_unit(np.column_stack([c[:,0],np.clip(c[:,1],-90,90)]))[:,2]*RE])); out.append(shapely.make_valid(q))
    return np.array(out,object)
def compare(lab,m,X,names):
    A=m.areas(X)*RE**2; ref=every(m,X,np.radians(.1)); F=flat(lonlat_view(ref[0],ref[1])); base=set(map(tuple,np.sort(crossing_pairs(m,X),1))); rb=regions(m,base)
    L=arc(m,X)*RE/1e3; D=deviation(m,X); print("\n",lab,"| points",len(X),"| longest edge %.0f km, edges over 1 deg: %d of %d"%(L.max(),(L>111.2).sum(),m.ne),"| largest deviation %.1f km (edge of %.0f km), edges off by over 1 km: %d, 10 km: %d"%(D.max(),L[D.argmax()],(D>1).sum(),(D>10).sum()),"| crossings in the map",len(base),"regions crossing themselves",len(rb),flush=True)
    un0=shapely.area(F).sum()-shapely.union_all(F).area
    opts={"no extra points":(m,X),"over 1 deg":every(m,X,np.radians(1.)),"25 km":every(m,X,25e3/RE)}
    k=np.zeros(m.ne)
    q=(m,X)
    for _ in range(12):   # halve the edges that are off by more than 1 km
        d=deviation(*q)>1
        if not d.any(): break
        q=sub(q[0],q[1],d.astype(int))
    opts["where off by over 1 km"]=q
    for o,(mm,Y) in opts.items():
        G=flat(lonlat_view(mm,Y)); a=shapely.area(G); ok=A>1e6; e=np.abs(a-shapely.area(F))[ok]/A[ok]; s=shapely.area(shapely.symmetric_difference(G,F))[ok]/A[ok]; c=crossed(mm,Y); un=shapely.area(G).sum()-shapely.union_all(G).area; w=np.flatnonzero(ok)[np.argmax(e)]; w2=np.flatnonzero(ok)[np.argmax(s)]
        print("  %-24s points %6d | area diff median %.4f%% max %.3f%% (%s) over 1%%: %d | shape diff median %.3f%% max %.2f%% (%s) over 5%%: %d | crossings %d, regions crossing themselves %d | overlap %.0f km2 (map %.0f)"%(o,len(Y),100*np.median(e),100*e.max(),names[w],(e>.01).sum(),100*np.median(s),100*s.max(),names[w2],(s>.05).sum(),len(c),len(regions(mm,c)),un/1e6,un0/1e6),"| crossing:",[names[r]+" %.0f km2"%(A[r]/1e6) for r in list(regions(mm,c))[:4]],"| without Antarctica: area max %.2f%%, shape max %.2f%%, crossings %d"%(100*np.where(np.array(names)[ok]!="Antarctica",e,0).max(),100*np.where(np.array(names)[ok]!="Antarctica",s,0).max(),sum(names.index("Antarctica") not in (set(mm.reg[mm.inv==x])|set(mm.reg[mm.inv==y])) for x,y in c) if "Antarctica" in names else -1),flush=True)
if __name__=="__main__":
    W=load_world(); w=W[(W.pop_est>0)&(W.continent!="Seven seas (open ocean)")&(W.gdp_md_est>0)].reset_index(drop=True); N=list(w.name)
    def go(lab,g,G,support=True,repair=True,col="gdp_md_est"):
        m=read(g,True)
        if support: q,Y=every(m,m.points,np.radians(1.)); q.points=Y; m=q
        mm,X,i=flow(m,g[col].to_numpy(float),sphere_grid(G),options=MorphOptions(show_progress=False),repair=repair); compare(lab+", grid %d%s, %s mean %.1f%%"%(G,", repaired" if repair else "",i["status"],i["err"].mean_error_pct),mm,X,N)
    go("world GDP",w,256); go("world GDP",w,512); go("world GDP",w,256,repair=False); go("world population",w,512,col="pop_est")
    c=w.copy(); c.geometry=shapely.coverage_simplify(np.asarray(w.geometry),3.); print("coarse points",len(read(c,True).points))
    go("coarse 3 deg, GDP, with marked points",c,256); go("coarse 3 deg, GDP, input points only",c,256,support=False)
