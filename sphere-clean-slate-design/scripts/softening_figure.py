from softening_runs import *; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from library_reference import lib
D=data()
def ae(P,c): # equal-area azimuthal around c (lon,lat)
    lo,la=np.radians(c); z=np.array([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)]); e=np.array([-np.sin(lo),np.cos(lo),0]); n=np.cross(z,e); k=np.sqrt(2/np.maximum(1+P@z,1e-9)); return np.column_stack([P@e*k,P@n*k])
fig,ax=plt.subplots(2,4,figsize=(15,8))
g,val,sph=D["world"]; m,v=load("world"); gi=list(g.name).index("Greenland"); sets=[("Input",m,m.points)]
r=lib("world",g,val,True,512); q=read(r.to_geodataframe(),True); sets.append(("Today's grid, 512",q,q.points))
for t,k in (("Without grid, no softening",{}),("Without grid, soft then sharp",dict(soft=1.,sharpen=.8,theta=1e-6))): mm,Y,_,_=flow_soft(m,v,False,**k); sets.append((t,mm,Y))
for j,(t,mm,Y) in enumerate(sets):
    k=mm.reg==gi; c=Y[mm.a[k]].mean(0); c/=np.linalg.norm(c); p=ae(Y,(np.degrees(np.arctan2(c[1],c[0])),np.degrees(np.arcsin(c[2]))))*6371; ln=np.stack([p[mm.a[k]],p[mm.b[k]]],1); x=ax[0,j]; x.add_collection(LineCollection(ln,colors="#1f4e79",lw=.8)); z=ln.reshape(-1,2); h=np.ptp(z,axis=0).max()*.55; o=(z.max(0)+z.min(0))/2; x.set_xlim(o[0]-h,o[0]+h); x.set_ylim(o[1]-h,o[1]+h); cr=crossing_pairs(mm,Y); on=[e for e in cr if all(gi in mm.reg[mm.inv==u] for u in e)]
    for e in on: w=p[np.r_[mm.lo[e],mm.hi[e]]].mean(0); x.plot(*w,"o",mfc="none",mec="#c0392b",ms=7)
    A=mm.areas(Y)[gi]*6371**2; T=(v/v.sum()*m.areas().sum())[gi]*6371**2; x.set_title("%s\nGreenland, %d crossings\narea %s km², target %s km²"%(t,len(on),format(round(A),","),format(round(T),",")),fontsize=9); x.set_xlabel("frame is %s km wide"%format(round(2*h),","),fontsize=8)
g,val,_=D["states"]; m,v=load("states"); sets=[("Input",m,m.points)]; r=lib("states",g,val,False,256); q=read(r.to_geodataframe(),False); sets.append(("Today's grid, 256",q,q.points))
for t,k in (("Without grid, no softening",{}),("Without grid, soft then sharp",dict(soft=1.,sharpen=.6,dmax=.4))): mm,Y,_,_=flow_soft(m,v,False,**k); sets.append((t,mm,Y))
for j,(t,mm,Y) in enumerate(sets):
    x=ax[1,j]; x.add_collection(LineCollection(np.stack([Y[mm.lo],Y[mm.hi]],1),colors="#1f4e79",lw=.5)); x.autoscale(); cr=crossing_pairs(mm,Y)
    for e in cr: w=Y[np.r_[mm.lo[e],mm.hi[e]]].mean(0); x.plot(*w,"o",mfc="none",mec="#c0392b",ms=7)
    x.set_title("%s\nUS states, %d crossings"%(t,len(cr)),fontsize=9)
for x in ax.ravel(): x.set_aspect("equal"); x.set_xticks([]); x.set_yticks([])
fig.tight_layout(); fig.savefig("softening.png",dpi=110)
