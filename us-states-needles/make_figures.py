"""Figures of the two removed needles of the bundled US states, and of the results that change.

Run from the root of a carto-flow checkout with the change:  uv run python make_figures.py
The old data is read from git (the parent of the change). PNGs are written next to this file.
"""

import io
import subprocess
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

import carto_flow.data as data
from carto_flow import compact_coverage, create_symbol_cartogram

warnings.simplefilter("ignore")
OUT = Path(__file__).resolve().parent
PATH = "src/carto_flow/data/us_states.parquet"
OLD = "55453b8"  # main before the change
B = gpd.read_parquet(io.BytesIO(subprocess.check_output(["git", "show", f"{OLD}:{PATH}"])))
A = gpd.read_parquet(PATH)
POP = data.load_us_census(contiguous_only=False).set_index("State Name")["Population"]


def control():
    """The old data with one Wyoming vertex moved by about 10 cm."""
    g = B.copy()
    k = g.index[g["name"] == "Wyoming"][0]
    c = shapely.get_coordinates(g.geometry[k])
    c[1] += 1e-6
    g.loc[k, "geometry"] = shapely.set_coordinates(np.array([g.geometry[k]]), c)[0]
    return g


CACHE = {}


def L(w, t):
    if (w, t) not in CACHE:
        g = {"before": B, "after": A, "control": control()}[w].copy()
        g["pop"] = g["name"].map(POP).astype(float)
        if t.startswith("compact"):
            r = compact_coverage(g, float(t[7:]))
        else:
            c48 = g[~g["name"].isin(["Alaska", "Hawaii"])].reset_index(drop=True).to_crs(5070)
            r = create_symbol_cartogram(c48, "pop", layout=t, show_progress=False)
        CACHE[w, t] = r.to_geodataframe()
    return CACHE[w, t]


COL={"Tennessee":"#f4a582","Kentucky":"#92c5de","Virginia":"#b8e186","North Carolina":"#fee08b","West Virginia":"#ddd"}
def m(c,o): 
    f=np.array([111320*np.cos(np.radians(o[1])),110570]); return (np.asarray(c)-o)*f
def stretched(ax,g,ref,title,ylim):
    """The regions with the width across the needle stretched: x is the distance east of its base, y the offset
    from the needle's line. The mapping is continuous, so borders that touch or cross in the data do so here too."""
    base=ref[0]; R=m(ref,base); order=np.argsort(R[:,0]); R=R[order]; L=R[-1,0]-R[0,0]
    seen=[]
    for n,geo in zip(g["name"],g.geometry):
        if n not in COL: continue
        for p in shapely.get_parts(geo):
            c=m(shapely.get_coordinates(shapely.segmentize(p.exterior,0.001)),base)
            v=c[:,1]-np.interp(c[:,0],R[:,0],R[:,1])
            u=(c[:,0]-R[0,0])/1000
            ax.fill(u,v,color=COL[n],ec="k",lw=.8)
    ax.set_xlim(-0.03*L/1000,1.03*L/1000); ax.set_ylim(*ylim); ax.set_title(title)
    ax.set_xlabel("distance along the needle (km)"); ax.set_ylabel("offset across (m)")
def overview(ax,g,o,title):
    for n,geo in zip(g["name"],g.geometry):
        if n not in COL: continue
        for part in shapely.get_parts(geo):
            c=m(shapely.get_coordinates(part),o)/1000; ax.fill(*c.T,color=COL[n],ec="k",lw=.7)
    ax.set_xlim(-60,60); ax.set_ylim(-30,30); ax.set_aspect("equal"); ax.set_title(title); ax.set_xlabel("km")
def needle(fname,ref,name,ylim,key):
    fig=plt.figure(figsize=(13,9),constrained_layout=True)
    grid=fig.add_gridspec(2,2,height_ratios=[1,1.2])
    mid=np.array(ref).mean(0)
    top=fig.add_subplot(grid[0,:])
    overview(top,B,mid,"where it is (map to scale: the needle is too thin to see)")
    path=m(ref,mid)/1000
    top.plot(*path.T,color="red",lw=7,alpha=.45,label="the needle runs along this stretch"); top.legend(loc="lower right")
    for col,(g,lab) in enumerate(((B,"before"),(A,"after"))):
        stretched(fig.add_subplot(grid[1,col]),g,ref,f"{lab}: width stretched tens of thousands of times",ylim)
    fig.legend(handles=[plt.Rectangle((0,0),1,1,fc=COL[n],ec="k",label=n) for n in key],loc="outside lower center",ncols=len(key))
    fig.suptitle(name); fig.savefig(OUT / f"{fname}.png",dpi=100); plt.close(fig)
needle("needle_tennessee",[(-83.673285,36.599859),(-83.384362,36.656497),(-83.330592,36.672661)],"Tennessee needle between Kentucky and Virginia",(-.3,.2),["Kentucky","Tennessee","Virginia"])
needle("needle_north_carolina",[(-81.679376,36.585571),(-82.069901,36.570483)],"North Carolina needle between Tennessee and Virginia",(-.4,.3),["Tennessee","North Carolina","Virginia"])
def states(ax,g,title,color=None):
    gpd.GeoSeries(g.geometry.values,crs=g.crs).plot(ax=ax,color=[COL.get(n,"#eee") for n in g["name"]],edgecolor="k",lw=.4); ax.set_title(title); ax.set_axis_off()
def inp(g,crs): 
    g=g[~g["name"].isin(["Alaska","Hawaii"])]; return g.to_crs(crs)
for t,label,cont in (("compact0.3","compact_coverage, strength 0.3",False),("compact0.8","compact_coverage, strength 0.8",False),("tiles","tiles layout (population)",True),("packing","packing layout (population)",True)):
    cols=["before","after"]+(["control"] if t=="packing" else [])
    fig,ax=plt.subplots(1,1+len(cols),figsize=(6*(1+len(cols)),4.6),constrained_layout=True)
    for k,w in enumerate(cols):
        r=L(w,t)
        if cont: states(ax[k+1],r,w if w!="control" else "old data, one Wyoming vertex moved 10 cm")
        else:
            r48=r[~r["name"].isin(["Alaska","Hawaii"])].to_crs(5070); states(ax[k+1],r48,w+(""))
    states(ax[0],inp(A,5070),"input outline")
    fig.suptitle(label+" (result: old data | new data)"); fig.savefig(OUT / f"{t.replace('.', '')}.png",dpi=90); plt.close(fig)
