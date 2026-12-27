# Figures of this page. Run "python run.py before.pkl" with carto-flow of main and "python run.py after.pkl" with that of
# the branch, then "python make_figures.py".
import sys, pickle, numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection, LineCollection
b=pickle.load(open("before.pkl","rb")); a=pickle.load(open("after.pkl","rb"))
def rings(g): return [np.asarray(r.coords) for p in shapely.get_parts(g) if p.geom_type=="Polygon" for r in (p.exterior,*p.interiors)]
def diff(x,y): return np.array([shapely.symmetric_difference(shapely.make_valid(p),shapely.make_valid(q),grid_size=1e-9).area/max(shapely.make_valid(p).area,1e-30) for p,q in zip(x,y)])
for k in ("same1","same01"):
    for n in ("us","conus","world"):
        for lab,d in (("before",b),("after",a)):
            x=diff(d[n,"input"]["cells"],d[n,k]["cells"])
            u=lambda p: np.c_[np.cos(np.radians(p[:,1]))*np.cos(np.radians(p[:,0])),np.cos(np.radians(p[:,1]))*np.sin(np.radians(p[:,0])),np.sin(np.radians(p[:,1]))]
            s=np.linalg.norm(u(d[n,"input"]["start"])-u(d[n,k]["start"]),axis=1)*6371000
            print(f"{n} {k} {lab}: start m median {np.median(s):.3g} max {s.max():.3g}; cells median {np.median(x):.4%} max {x.max():.3%}; err {d[n,'input']['err']:.4f}/{d[n,k]['err']:.4f}; t {d[n,'input']['t']:.1f}")
lim={"conus":(-126,-66,24,50),"world":(-180,180,-90,90),"us":(-180,-65,15,73)}
for n,k in [("conus","same01"),("world","same01"),("us","same01")]:
    fig,axes=plt.subplots(1,2,figsize=(14,4.6 if n!="world" else 4.4))
    for ax,(lab,d) in zip(axes,(("before",b),("after",a))):
        cm=plt.get_cmap("tab20")
        for i,c in enumerate(d[n,"input"]["cells"]):
            for r in rings(c): ax.fill(r[:,0],r[:,1],color=cm(i%20),alpha=.35,lw=0)
        ax.add_collection(LineCollection([r for g in a[n,"regions"] for r in rings(g)],colors="0.35",linewidths=.5))
        ax.add_collection(LineCollection([r for g in d[n,"input"]["cells"] for r in rings(g)],colors="black",linewidths=1.0))
        ax.add_collection(LineCollection([r for g in d[n,k]["cells"] for r in rings(g)],colors="red",linewidths=1.0,linestyles="--"))
        ax.plot(*d[n,"input"]["start"].T,"k.",ms=4)
        x=diff(d[n,"input"]["cells"],d[n,k]["cells"])
        ax.set_title(f"{lab}: median cell difference {np.median(x):.3g} %".replace(f"{np.median(x):.3g} %",f"{100*np.median(x):.3g} %"))
        ax.set_xlim(lim[n][:2]); ax.set_ylim(lim[n][2:]); ax.set_aspect("equal")
    fig.tight_layout(); fig.savefig(f"{n}.png",dpi=110); plt.close(fig)
