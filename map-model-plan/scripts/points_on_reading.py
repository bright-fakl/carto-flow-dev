"""Longitude-latitude input computed in a projection centered on it: extra points on reading, or not"""
from export_points import *; from carto_flow.geo_utils.projection import resolve_projection, _densify; from pyproj import Transformer
def chk(y,crs):
    m=read(y,False); return len(m.points),len(crossing_pairs(m,m.points)),int((~shapely.is_valid(np.asarray(y.geometry))).sum())
def path(g,deg):
    """points on the shortest path of edges longer than deg, longitude and latitude"""
    def ring(c):
        P=lonlat_to_unit(c); w=2*np.arcsin(np.clip(np.linalg.norm(P[1:]-P[:-1],axis=1)/2,0,1)); k=np.maximum(np.ceil(w/np.radians(deg)),1).astype(int); out=[]
        for i in range(len(k)):
            out.append(c[i:i+1])
            if k[i]>1:
                f=tuple(c[i])>tuple(c[i+1]); a,b=(P[i+1],P[i]) if f else (P[i],P[i+1]); t=np.arange(1,k[i])/k[i]; q=(np.sin((1-t)*w[i])[:,None]*a+np.sin(t*w[i])[:,None]*b)/np.sin(w[i]); q=unit_to_lonlat(q); out.append(q[::-1] if f else q)
        return np.vstack(out+[c[-1:]])
    from carto_flow.geo_utils.projection import _map_sequences
    return np.array([_map_sequences(x,ring) for x in np.asarray(g.geometry)],object)
W=load_world(); af=W[(W.continent=="Africa")&(W.pop_est>0)].reset_index(drop=True); eu=W[(W.continent=="South America")&(W.pop_est>0)].reset_index(drop=True); co=af.copy(); co.geometry=shapely.coverage_simplify(np.asarray(af.geometry),3.)
for lab,g in (("Africa",af),("Africa, simplified to 3 degrees",co),("South America",eu)):
    r=resolve_projection(g,"auto"); crs=r.crs; T=lambda q: gpd.GeoDataFrame(g.drop(columns="geometry"),geometry=gpd.GeoSeries(q,crs=4326).to_crs(crs).values,crs=crs)
    V={"25 km (today)":r.forward(g),"no points":g.to_crs(crs),"over 1 degree, on the shortest path":T(path(g,1.)),"exact shortest path (0.05 degree)":T(path(g,.05))}
    lon=T(_densify(np.asarray(g.geometry),.05)); ex=np.asarray(V["exact shortest path (0.05 degree)"].geometry); print("\n",lab,"coordinates in input",len(shapely.get_coordinates(g.geometry)))
    sd=lambda A,B: shapely.area(shapely.symmetric_difference(shapely.make_valid(np.asarray(A,object)),shapely.make_valid(np.asarray(B,object))))/shapely.area(np.asarray(B,object))
    print("  input drawn straight in lon/lat against shortest paths: shape diff max %.3f%%"%(100*sd(lon.geometry,ex).max()))
    ref=None
    for k,x in V.items():
        s=sd(x.geometry,ex); c=[]
        for val in ("pop_est","gdp_md_est"):
            f=create_flow_cartogram(x,val,projection=None,options=MorphOptions(show_progress=False)); y=f.to_geodataframe(); e=f.get_errors(); n,cr,inv=chk(y,crs)
            if val=="pop_est":
                if ref is None: ref=np.asarray(y.geometry)
                d=sd(y.geometry,ref); c.append("result against today: shape diff median %.2f%% max %.2f%%"%(100*np.median(d),100*d.max()))
            c.append("%s %s mean %.2f max %.1f%% crossings %d invalid %d"%(val,f.status,e.mean_error_pct,e.max_error_pct,cr,inv))
        print("  %-36s coordinates %6d input shape diff max %.3f%% |"%(k,len(shapely.get_coordinates(x.geometry)),100*s.max())," | ".join(c),flush=True)
