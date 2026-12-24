import sys, warnings, time, pickle, resource, numpy as np, shapely
import carto_flow.data as data
from carto_flow import compact_coverage
from carto_flow.geo_utils import geodesic_area
name=sys.argv[1]; tag=sys.argv[2]
w=data.load_world()
g={"world":w,"africa":w[w.continent=="Africa"] if "continent" in w else w,"states":data.load_us_states()}[name]
kw={}
with warnings.catch_warnings(record=True) as rec:
    warnings.simplefilter("always")
    t=time.perf_counter(); r=compact_coverage(g,0.3,projection="sphere"); t=time.perf_counter()-t
out=r.geometries
e=np.abs(r.area_error_pct); ga=np.asarray(geodesic_area(g))
d=np.abs(np.asarray(geodesic_area(out))/ga-1)
print(name,tag,"time %.1fs rss %.0f MB"%(t,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),"invalid",int((~out.is_valid).sum()),
 "area err vs target (result prop) max %.3f%% median %.4f%%"%(np.nanmax(e),np.nanmedian(e)),"vs input max %.3f%%"%(100*d.max()),"vertices",int(shapely.get_num_coordinates(out.geometry.values).sum()))
for x in rec: print("  W:",str(x.message)[:200])
P=shapely.STRtree(out.geometry.values); i,j=P.query(out.geometry.values,predicate="intersects"); i,j=i[i<j],j[i<j]
ov=shapely.area(shapely.intersection(out.geometry.values[i],out.geometry.values[j])) ; bad=ov>1e-6
print("  overlapping pairs >1e-6 deg2:",int(bad.sum()), "total %.2e deg2"%ov.sum())
if tag=="new":
    m=r._map; c=m.crossings(); a,b,l,rr=m.borders()
    lab=m.landmasses()
    from carto_flow.compaction.sphere import _landmasses
    L=_landmasses(m); ring_of=m.ring_region
    pl={}
    A,B,ring=m.edges(); 
    ed={}
    for p,q,k in zip(A,B,ring): ed[(min(p,q),max(p,q))]=L[m.ring_polygon[k]]
    same=sum(ed[(a[x],b[x])]==ed[(a[y],b[y])] for x,y in c)
    print("  crossings",len(c),"within a landmass",same,"points",len(m.points),"shared borders",int(((l>=0)&(rr>=0)).sum()),"landmasses",L.max()+1,"edge-landmasses",lab.max()+1)
pickle.dump((list(out.geometry.values),r.area_error_pct),open(sys.argv[3],"wb"))
