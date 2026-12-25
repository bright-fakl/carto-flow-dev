"""Remove the two needles of the bundled US states (run once, from the repository root)."""
import geopandas as gpd, numpy as np, shapely
from shapely.geometry import MultiPolygon, Polygon
PATH="src/carto_flow/data/us_states.parquet"
g=gpd.read_parquet(PATH)
G=dict(zip(g["name"],g.geometry)); i={n:k for k,n in zip(g.index,g["name"])}
def edit(name, move=None, drop=()):
    """Move or drop the given vertices of the largest part of ``name``; all other coordinates are kept."""
    parts=list(shapely.get_parts(G[name]))
    k=max(range(len(parts)),key=lambda j:parts[j].area)
    assert not parts[k].interiors
    c=[tuple(p) for p in parts[k].exterior.coords]
    move=move or {}
    assert set(move)|set(drop) <= set(c), name
    parts[k]=Polygon([move.get(p,p) for p in c if p not in drop])
    g.loc[i[name],"geometry"]=parts[0] if G[name].geom_type=="Polygon" else MultiPolygon(parts)

# the two needles, as vertices of the region that loses them
edit("Tennessee",drop=[(-83.384362,36.656497),(-83.330592,36.672661),(-83.384361,36.656496),(-83.673284,36.599859)])
edit("North Carolina",drop=[(-82.069901,36.570483),(-81.679375,36.585573)])
# the Virginia side of each needle takes the coordinates of the other side
edit("Virginia",move={(-83.384361,36.656496):(-83.384362,36.656497),
                      (-83.673284,36.599859):(-83.673285,36.599859),
                      (-81.679375,36.585573):(-81.679376,36.585571)})
g.to_parquet(PATH,compression="zstd")
