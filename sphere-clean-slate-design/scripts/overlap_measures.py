"""Crossing pairs of edges, invalid regions and overlap area, the same for both surfaces."""
import numpy as np, shapely
from model import *
def crossing_pairs(m,Y):
    """exact test on straight lines: the plane itself, or the six gnomonic faces around the sphere"""
    a,b=Y[m.lo],Y[m.hi]; out=[]
    if not m.sphere: charts=[(np.arange(m.ne),a,b)]
    else:
        charts=[]; M=a+b; M/=np.linalg.norm(M,axis=1)[:,None]
        for ax in range(3):
            for s in (1,-1):
                u,v=(ax+1)%3,(ax+2)%3; c=M[:,ax]*s; k=np.flatnonzero((c>.3)&(np.abs(M[:,u])<1.3*c)&(np.abs(M[:,v])<1.3*c)&(a[:,ax]*s>.1)&(b[:,ax]*s>.1)); f=lambda p:np.column_stack([p[:,u],p[:,v]])/(p[:,ax]*s)[:,None]; charts.append((k,f(a[k]),f(b[k])))
    for k,p,q in charts:
        if not len(k): continue
        l=shapely.linestrings(np.stack([p,q],1)); i,j=shapely.STRtree(l).query(l); z=i<j; i,j=i[z],j[z]; I,J=k[i],k[j]
        z=(m.lo[I]!=m.lo[J])&(m.lo[I]!=m.hi[J])&(m.hi[I]!=m.lo[J])&(m.hi[I]!=m.hi[J]); i,j,I,J=i[z],j[z],I[z],J[z]
        o=lambda A,B,C:(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(B[:,1]-A[:,1])*(C[:,0]-A[:,0])
        z=(o(p[i],q[i],p[j])*o(p[i],q[i],q[j])<0)&(o(p[j],q[j],p[i])*o(p[j],q[j],q[i])<0); out.append(np.column_stack([I[z],J[z]]))
    return np.unique(np.vstack(out),axis=0) if out else np.empty((0,2),int)
def overlap(m,Y):
    """invalid regions, and the area covered twice as a share of the total (equal-area coordinates)"""
    from view import rings, lonlat_view
    bad=0; P=[]
    if m.sphere:
        g=lonlat_view(m,Y); P=[shapely.transform(x,lambda c:np.column_stack([np.radians(c[:,0]),lonlat_to_unit(c)[:,2]])) for x in g]
    else:
        for r in range(m.n):
            R_=[shapely.Polygon(q) for q in rings(m,Y,r) if len(q)>2]; ar=np.array([_sg(q.exterior) for q in R_]); x=shapely.union_all([shapely.make_valid(q) for q,s in zip(R_,ar) if s>0]); h=[shapely.make_valid(q) for q,s in zip(R_,ar) if s<=0]; P.append(shapely.difference(x,shapely.union_all(h)) if h else x)
    P=[shapely.make_valid(x) for x in P]; A=sum(x.area for x in P); return (A-shapely.union_all(P).area)/A*100
def _sg(r): c=np.asarray(r.coords); return .5*np.sum(c[:-1,0]*c[1:,1]-c[1:,0]*c[:-1,1])
def summary(m,Y):
    c=crossing_pairs(m,Y); e=np.unique(c); reg=np.unique(m.reg[np.isin(m.inv,e)]) if len(e) else []; return len(c),len(reg),overlap(m,Y)
