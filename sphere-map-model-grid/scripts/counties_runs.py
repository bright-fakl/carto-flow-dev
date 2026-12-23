"""Counties, on the plane and on the sphere, against the library."""
from flow_runs import *
c=load_us_census(population=True,level="county")
for sph,G in ((False,1024),(False,2048)):
    v=c.Population.to_numpy(float)
    for rep in (False,True): 
        for _ in range(1 if rep else 2): p={}; t=time.perf_counter(); m=read(c,sph); t1=time.perf_counter()-t; mm,X,i=flow(m,v,grids(None,c,sph,G),repair=rep,prof=p); t=time.perf_counter()-t
        show("model counties read %.2f"%t1+(" repair" if rep else ""),mm,X,i,t,p); print(i["log"][-3:])
    lib("counties",c,"Population",sph,G,rep=1)
    if G==1024: lib("counties",c,"Population",sph,G,rep=1,validity="repair-crossings")
