import warnings; warnings.filterwarnings("ignore")
from flow_runs import *; from view import lonlat_view, globe_view; import matplotlib.pyplot as plt, geopandas as gpd
G=sphere_grid(72); S_=Surface(True,G,MorphOptions())
def one(ll): P=lonlat_to_unit(np.array(ll,float)); n=len(P); i=np.arange(n); m=Map(True,P,i,(i+1)%n,np.zeros(n,int),1); J=m.jump_matrix(); m.jump=lambda d:J@d; return m
m=one([(-100,55),(20,55),(140,55)]); fig,ax=plt.subplots(1,3,figsize=(12,3.6),gridspec_kw=dict(width_ratios=[1,1.5,1.5]))
t=np.linspace(0,1,80)[:,None]; P=m.points
for k in range(3):
    a,b=P[k],P[(k+1)%3]; g=(1-t)*a+t*b; g/=np.linalg.norm(g,axis=1)[:,None]; ax[0].plot(g[:,0],g[:,1],color="#1f5fa8",lw=2); l=np.radians(np.array([-100,20,140,260])[k:k+2]); la=np.radians(55); s=np.linspace(*l,80); ax[0].plot(np.cos(la)*np.cos(s),np.cos(la)*np.sin(s),color="#c0504d",lw=1.6,ls="--")
for r in (15,35,55,75): ax[0].add_patch(plt.Circle((0,0),np.cos(np.radians(r)),fill=False,color="#bbb",lw=.6))
ax[0].plot(P[:,0],P[:,1],"o",color="k",ms=5); ax[0].plot(0,0,"x",color="k"); ax[0].set_aspect("equal"); ax[0].set_axis_off(); ax[0].set_title("Seen from above the pole:\nblue shortest paths, red straight in lon/lat",fontsize=9)
for a,g_,tt in ((ax[1],False,"On the grid, straight in longitude and latitude:\n2.1 times the true area"),(ax[2],True,"On the grid, shortest paths")):
    r=S_.density(m,P,np.ones(1),0.,g_); r-=np.round(r.min()); cell=np.diff(np.sin(np.linspace(-np.pi/2,np.pi/2,G.sy+1)))[:,None]*2*np.pi/G.sx; print(g_,(r*cell).sum()/m.areas()[0]); a.imshow(r[18:],origin="lower",extent=(-180,180,0,90),cmap="Blues",vmin=0,vmax=1.4,aspect="auto"); a.set_title(tt,fontsize=9); a.set_xlabel("longitude",fontsize=8); a.set_ylabel("latitude",fontsize=8); a.tick_params(labelsize=7)
fig._a=ax; plt.tight_layout(); plt.savefig("edge.png",dpi=130)
W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True); m=read(w,True); v=w.pop_est.to_numpy(float); m2,X,i=flow(m,v,sphere_grid(512),repair=True); r=create_flow_cartogram(w,"pop_est",projection="sphere",options=MorphOptions(show_progress=False,grid=512)).to_geodataframe()
fig,ax=plt.subplots(1,3,figsize=(15,3.2)); c=[plt.cm.Set3(k%12) for k in range(len(w))]
for a,t,g in zip(ax,("Input","Library today","Map model with the same grid solver"),(w.geometry,r.geometry,gpd.GeoSeries(lonlat_view(m2,X),crs=4326))):
    gpd.GeoSeries(np.asarray(g),crs=4326).segmentize(1).to_crs("EPSG:8857").plot(ax=a,color=c,edgecolor="#555",lw=.25); a.set_title(t,fontsize=11); a.set_axis_off()
plt.tight_layout(); plt.savefig("maps.png",dpi=130)
