import sys, numpy as np, shapely, geopandas as gpd
from shapely import STRtree

def rings(g):
    for k,p in enumerate(shapely.get_parts(g)):
        yield (k,0), shapely.get_coordinates(p.exterior)[:-1]
        for h,r in enumerate(p.interiors): yield (k,h+1), shapely.get_coordinates(r)[:-1]

def needles(gdf, names, W=1.0):
    geo = gdf.crs.is_geographic
    out=[]
    for i,g in enumerate(gdf.geometry):
        for rid,c in rings(g):
            n=len(c)
            a=c; b=np.roll(c,-1,axis=0)
            segs=shapely.linestrings(np.stack([a,b],1)); pts=shapely.points(c)
            tol = W/(111320*0.2) if geo else W
            q=STRtree(segs).query(pts,predicate="dwithin",distance=tol)
            for v,e in zip(*q):
                if e==v or e==(v-1)%n: continue
                p=c[v]; s=np.array([a[e],b[e]])
                f=np.array([111320*np.cos(np.radians(p[1])),110570]) if geo else np.ones(2)
                P=(s-p)*f; d=P[1]-P[0]; t=np.clip(-P[0]@d/max(d@d,1e-30),0,1)
                dist=np.hypot(*(P[0]+t*d))
                if dist>=W: continue
                # along-ring length between vertex and segment
                L=np.hypot(*((b-a)*f).T); cum=np.r_[0,np.cumsum(L)]; per=cum[-1]
                s0=cum[v]; s1=cum[e]+t*L[e]; al=min(abs(s1-s0),per-abs(s1-s0))
                if al<=max(10*W,3*dist): continue
                out.append((names[i],rid,int(v),int(e),dist,al,p.copy(),n))
    return out

def summarize(out):
    groups={}
    for name,rid,v,e,d,al,p,n in out: groups.setdefault((name,rid),[]).append((v,d,al,p))
    for (name,rid),l in groups.items():
        m=max(l,key=lambda x:x[2])
        print(f"   {name} ring{rid}: {len(l)} vertex-edge pairs, min width {min(x[1] for x in l):.3g} m, max along {m[2]:.0f} m at {m[3]}; verts {sorted({x[0] for x in l})[:12]}")

def topo(gdf,names):
    geo=gdf.crs.is_geographic
    g=gdf.geometry.values
    print("  invalid:",[names[i] for i in range(len(g)) if not shapely.is_valid(g[i])])
    ea=gdf.to_crs("ESRI:54034" if geo else gdf.crs).geometry.values
    ea=shapely.make_valid(ea)
    q=STRtree(ea).query(ea,predicate="intersects")
    ov=[]
    for i,j in zip(*q):
        if i<j:
            x=ea[i].intersection(ea[j])
            if x.area>0: ov.append((x.area,names[i],names[j]))
    ov.sort(reverse=True)
    print(f"  overlaps: {len(ov)} pairs, total {sum(o[0] for o in ov):.3g} m2; largest", [(round(a,2),n,m) for a,n,m in ov[:5]])
    u=shapely.union_all(ea)
    holes=[shapely.Polygon(r) for p in shapely.get_parts(u) for r in p.interiors]
    thin=[(h.area, 2*h.area/h.length) for h in holes if 2*h.area/h.length<50]
    print(f"  union holes: {len(holes)}, thin (<50 m mean width): {len(thin)}", [(round(a,2),round(w,4)) for a,w in sorted(thin,reverse=True)[:6]])
    try:
        bad=shapely.coverage_invalid_edges(g)
        print("  coverage_invalid_edges rows:",[names[i] for i,b in enumerate(bad) if b is not None and not b.is_empty])
    except Exception as ex: print(ex)

def namecol(g):
    for c in ("name","District Name","County Name","State Name","NAME"):
        if c in g: 
            return [f"{a}/{b}" for a,b in zip(g[c], g.get("State Abbreviation", g.index))]
    return list(map(str,g.index))

if __name__ == "__main__":
    # uv run python scan_datasets.py  (from the root of a carto-flow checkout)
    for f in ["us_states", "world", "us_census_2020_state", "us_census_2020_congressional_district", "us_census_2020_county"]:
        gdf = gpd.read_parquet(f"src/carto_flow/data/{f}.parquet")
        gdf = gdf[~gdf.geometry.isna()].reset_index(drop=True)
        names = namecol(gdf)
        print("==", f, len(gdf))
        found = needles(gdf, names)
        print("  vertex-edge pairs closer than 1 m:", len(found))
        summarize(found)
        topo(gdf, names)
