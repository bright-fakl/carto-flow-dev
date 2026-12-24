"""landmass scaling 'flow': coast edges and cell owners from the model against the library's own"""
from cells_from_borders import *; from landmass_views import comp
from carto_flow.flow_cartogram import sphere_component_flow as scf
for lab,g in (("world",W),):
    rings=SphereRings(list(to_plane(g).geometry)); labels=scf.sphere_polygon_components(rings); n=labels.max()+1
    t=time.perf_counter(); e=scf._coast_edges(rings,labels,n,1.); t=time.perf_counter()-t; m=read(g,True); L,k,cnt=comp(m)
    P=lambda q:np.linalg.norm(q[0]-q[1],axis=1).sum()*RE/1e3
    t1=time.perf_counter(); c=cnt[m.inv]==1; l=np.linalg.norm(m.points[m.a[c]]-m.points[m.b[c]],axis=1).sum()*RE/1e3; t1=time.perf_counter()-t1
    print("coast edges library",sum(len(q[0]) for q in e),"%.1f km"%sum(P(q) for q in e),"%.4f s"%t,"; from borders",c.sum(),"%.1f km"%l,"%.4f s"%t1, "largest component edges",max(len(q[0]) for q in e))
