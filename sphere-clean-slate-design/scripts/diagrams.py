from figs import *
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams["font.size"]=9
def box(ax,x,y,w,h,title,lines,fc,ec):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=.12",fc=fc,ec=ec,lw=1.2)); ax.text(x+w/2,y+h-.17,title,ha="center",va="top",weight="bold",fontsize=10.5,color="#1d2733"); ax.text(x+w/2,y+h-.55,"\n".join(lines),ha="center",va="top",fontsize=8.8,color="#1d2733",linespacing=1.45)
def arr(ax,a,b,c="#55626e"): ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=15,lw=1.6,color=c))
fig,ax=plt.subplots(figsize=(12,5.6)); ax.set_xlim(0,12); ax.set_ylim(0,5.6); ax.set_axis_off()
g,ge,b,be,o,oe=("#eceff2","#7b8794","#dcebf5","#3b7ea1","#fae6d8","#c2703d")
box(ax,.1,2.1,1.8,1.6,"Your data",["any GIS file,","any coordinate","system"],g,ge)
box(ax,2.4,1.9,2.0,2.0,"Read",["borders become points","on the surface; cuts at","longitude 180 close,","poles become ordinary","points"],o,oe)
box(ax,4.95,1.9,2.6,2.0,"The map",["points and borders,","on a plane or on a sphere","","no poles, no longitude 180,","no map edge"],b,be)
box(ax,8.1,1.9,1.9,2.0,"View",["the only place where","the sphere is cut open:","at a map edge","or a horizon"],o,oe)
box(ax,10.45,2.1,1.45,1.6,"You see",["flat map, globe,","GeoDataFrame,","GeoJSON"],g,ge)
box(ax,3.7,4.35,5.1,1.1,"Cartogram methods",["flow · Voronoi · symbols · tiles","noncontiguous · splits · dots · compaction"],b,be)
box(ax,3.7,.15,5.1,1.1,"Save, load, animate",["work on the points themselves:","nothing is converted, nothing is lost"],b,be)
arr(ax,(1.9,2.9),(2.4,2.9)); arr(ax,(4.4,2.9),(4.95,2.9)); arr(ax,(7.55,2.9),(8.1,2.9)); arr(ax,(10,2.9),(10.45,2.9))
arr(ax,(5.8,3.9),(5.8,4.35)); arr(ax,(6.7,4.35),(6.7,3.9)); arr(ax,(5.8,1.9),(5.8,1.25)); arr(ax,(6.7,1.25),(6.7,1.9))
fig.savefig("fig/overview.png",dpi=130,bbox_inches="tight"); plt.close(fig)
# reading
fig,ax=plt.subplots(1,3,figsize=(13,3.7),gridspec_kw=dict(width_ratios=[1.5,1,1.5]))
A=W[W.name=="Antarctica"].geometry.iloc[0]; big=max(A.geoms,key=lambda p:p.area) if A.geom_type=="MultiPolygon" else A
gpd.GeoSeries([big]).plot(ax=ax[0],color="#c9ced3"); x,y=big.exterior.xy; x,y=np.array(x),np.array(y); seam=(np.abs(x[1:])>=179.999)&(np.abs(x[:-1])>=179.999)|((y[1:]<=-89.99)&(y[:-1]<=-89.99))
for i in range(len(x)-1): ax[0].plot(x[i:i+2],y[i:i+2],color="#c0392b" if seam[i] else "#1f5f8b",lw=2.4 if seam[i] else 1)
ax[0].set_aspect(2.2); ax[0].set_title("In the file: Antarctica needs edges along\nlongitude ±180 and the pole (red)",fontsize=9); ax[0].set_xlabel("longitude"); ax[0].set_ylabel("latitude"); ax[0].set_ylim(-92,-60)
k=list(W.name).index("Antarctica"); s=globe_view(m,m.points,0,-90); ax[1].add_patch(plt.Circle((0,0),.5,fc="#eef3f7",ec="none")); gpd.GeoSeries([s[k]]).plot(ax=ax[1],color="#c9ced3",edgecolor="#1f5f8b"); ax[1].plot(0,0,"+",color="#333"); ax[1].text(.02,.02,"south pole",fontsize=8); ax[1].set_xlim(-.5,.5); ax[1].set_ylim(-.5,.5); ax[1].set_axis_off(); ax[1].set_title("In the map: the red edges cancel,\nonly the coast is left",fontsize=9)
P=lonlat_to_unit(np.array([[-123.,49],[-95,49]])); t=np.linspace(0,1,60)[:,None]; q=(1-t)*P[0]+t*P[1]; q/=np.linalg.norm(q,axis=1)[:,None]; c=unit_to_lonlat(q); ax[2].plot(c[:,0],c[:,1],"--",color="#8a97a3",label="shortest path between the two ends"); ax[2].plot([-123,-95],[49,49],color="#1f5f8b",label="border as drawn in the file")
n=6; u=np.linspace(-123,-95,n+2); ax[2].plot(u[1:-1],0*u[1:-1]+49,"o",mfc="white",mec="#c2562d",ms=6,label="support points"); ax[2].plot([-123,-95],[49,49],"o",color="#1d2733",label="your points"); ax[2].set_ylim(48.6,50.4); ax[2].legend(fontsize=8,loc="upper right",frameon=False); ax[2].set_xlabel("longitude"); ax[2].set_ylabel("latitude"); ax[2].set_title("One long edge along 49° N: marked support points\nkeep the border where it was drawn",fontsize=9)
for a in (ax[0],ax[2]): a.spines[["top","right"]].set_visible(False)
fig.tight_layout(); fig.savefig("fig/reading.png",dpi=130)
print("49N deviation km",np.max(np.abs(c[:,1]-49))*111.2)
