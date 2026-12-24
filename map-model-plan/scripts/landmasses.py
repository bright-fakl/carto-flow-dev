"""components and coast edges: from shared points versus from the polygons (library)"""
from flow_common import *; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from carto_flow.geo_utils.plane import to_plane, RADIUS; from carto_flow.geo_utils.components import _periodic_pairs, contact_tolerance
from carto_flow.compaction.sphere import _landmasses
def comp(m):
    # polygons = connected edge loops of one region, joined by shared edges
    ne=len(m.a); 
    key={}
    n=len(m.points); node=m.reg.astype(np.int64)*n+m.a; node2=m.reg.astype(np.int64)*n+m.b
    u,i=np.unique(np.r_[node,node2],return_inverse=True); i,j=i[:ne],i[ne:]
    rings=connected_components(coo_matrix((np.ones(ne),(i,j)),shape=(len(u),)*2),directed=False)[1]
    lab=rings[i]; o=np.argsort(m.inv,kind="stable"); s=m.inv[o]; same=np.flatnonzero(s[1:]==s[:-1])
    a,b=lab[o[same]],lab[o[same+1]]; k=lab.max()+1
    L=connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(k,k)),directed=False)[1]
    return L[lab],k,np.bincount(m.inv,minlength=m.ne)
W=load_world(); s=load_us_census(population=True)
for lab,g in (("world",W),("states",s)):
    t=time.perf_counter(); m=read(g,True); t1=time.perf_counter(); L,k,cnt=comp(m); t2=time.perf_counter()
    geo=g.to_crs(4326); parts=shapely.get_parts(np.asarray(geo.geometry)); l2=_landmasses(parts)
    print(lab,"rings",k,"landmasses from borders",L.max()+1,"(rings with holes count apart), from polygons",l2.max()+1,"of",len(parts),"parts; read %.3f s, components %.3f s"%(t1-t,t2-t1),"borders shared by two %d, coast %d, more than two %d"%((cnt==2).sum(),(cnt==1).sum(),(cnt>2).sum()))
