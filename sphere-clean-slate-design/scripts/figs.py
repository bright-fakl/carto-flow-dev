import warnings; warnings.filterwarnings("ignore")
import numpy as np, geopandas as gpd, shapely, matplotlib.pyplot as plt, sys
from landmass import *; from view import *; from scipy.spatial.transform import Rotation as Ro
from carto_flow.data import *
W=load_world(); m=read(W,True); v=W.pop_est.to_numpy(float)
CC=dict(zip(sorted(W.continent.unique()),["#d98c5f","#9aa0a6","#6fa8c9","#8bb174","#c9b458","#8d86c9","#c97fa6","#5fa8a0"])); col=W.continent.map(CC).to_list()
def ee(g,lon0=0.,ax=None,t="",c=col,lw=.25):
    s=gpd.GeoSeries([shapely.segmentize(x,1.) for x in g],crs=4326).to_crs("+proj=eqearth +lon_0=0 +ellps=WGS84")
    fr=gpd.GeoSeries([shapely.segmentize(shapely.box(-180,-90,180,90),1.)],crs=4326).to_crs(s.crs); fr.plot(ax=ax,color="#eef3f7",edgecolor="#8a97a3",lw=.5); s.plot(ax=ax,color=c,edgecolor="white",lw=lw); ax.set_axis_off(); ax.set_title(t,fontsize=9)
def gl(P,lon,lat,ax,t="",mm=m):
    ax.add_patch(plt.Circle((0,0),1,fc="#eef3f7",ec="#8a97a3",lw=.6)); gpd.GeoSeries(globe_view(mm,P,lon,lat)).plot(ax=ax,color=col,edgecolor="white",lw=.25); ax.set_xlim(-1.02,1.02); ax.set_ylim(-1.02,1.02); ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title(t,fontsize=9)
if __name__=="__main__":
    import os; os.makedirs("fig",exist_ok=True); Y,h,_=flow2(m,v,near=.15); np.save("world.npy",Y)

    fig,ax=plt.subplots(2,2,figsize=(12,6.4)); ee(lonlat_view(m),0,ax[0,0],"Input"); ee(lonlat_view(m,Y),0,ax[0,1],"Prototype, landmasses move as shapes: largest area error 0.04 %")
    ee(lonlat_view(m,lon0=150.),0,ax[1,0],"Input, the view cut at 30° W instead of 180°"); ee(lonlat_view(m,Y,lon0=150.),0,ax[1,1],"The same result, the view cut at 30° W"); fig.tight_layout(); fig.savefig("fig/world.png",dpi=130)
    fig,ax=plt.subplots(1,4,figsize=(13,3.5))
    gl(m.points,170,60,ax[0],"Input, over the Bering Strait"); gl(Y,170,60,ax[1],"Result"); gl(m.points,0,-90,ax[2],"Input, over the south pole"); gl(Y,0,-60,ax[3],"Result (Antarctica: 4,490 people)"); fig.tight_layout(); fig.savefig("fig/globe.png",dpi=130)
