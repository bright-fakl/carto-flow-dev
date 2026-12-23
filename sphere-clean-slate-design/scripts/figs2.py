from figs import *
from crossings import valid
from carto_flow import create_flow_cartogram, MorphOptions
Y=np.load("world.npy")
c=create_flow_cartogram(W,"pop_est",projection="sphere",options=MorphOptions(grid=512,component_scaling="flow",show_progress=False)); o=c.to_geodataframe(); mo=read(o,True); T=np.maximum(v/v.sum()*m.areas().sum(),1e-3*m.areas().mean())
r=np.abs(mo.areas()/T-1)*100; r2=np.abs(m.areas(Y)/T-1)*100; print("today",c.status,"mean",r.mean(),"max",r.max(),"within1",(r<1).sum(),"proto",r2.mean(),r2.max())
fig,ax=plt.subplots(1,3,figsize=(15,3)); ee(lonlat_view(m),0,ax[0],"Input"); ee(lonlat_view(mo),0,ax[1],"Library today, grid 512, component_scaling=\"flow\""); ee(lonlat_view(m,Y),0,ax[2],"Prototype without a grid"); fig.tight_layout(); fig.savefig("fig/today.png",dpi=130)
for t in (.25,.5,.75):
    Z=(1-t)*m.points+t*Y; Z/=np.linalg.norm(Z,axis=1)[:,None]; A=m.areas(Z); lo=np.minimum(m.areas(),m.areas(Y))*.9; hi=np.maximum(m.areas(),m.areas(Y))*1.1; print("frame",t,"crossings",valid(m,Z),"regions with area outside the two end states by >10%:",((A<lo)|(A>hi)).sum())
z=np.load("states.npz"); s=load_us_census(population=True); mp=read(s,False); ms=read(s,True)
def draw(ax,mm,P,**k):
    from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(np.stack([P[mm.lo],P[mm.hi]],1),**k)); ax.autoscale(); ax.set_aspect("equal"); ax.set_axis_off()
fig,ax=plt.subplots(1,2,figsize=(12,4)); draw(ax[0],mp,mp.points,color="#5b6770",lw=.6); ax[0].set_title("Input",fontsize=9)
draw(ax[1],mp,z["yp"],color="#c2562d",lw=1.3); draw(ax[1],ms,z["q"],color="#1f5f8b",lw=.6); ax[1].set_title("Result computed in the plane (orange) and on the sphere (blue), same code",fontsize=9); fig.tight_layout(); fig.savefig("fig/states.png",dpi=130)
