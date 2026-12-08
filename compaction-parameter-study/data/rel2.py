from analyze import *
import numpy as np
for case,(x,y) in (("us",("OH","MI")),("eu",("France","Italy"))):
    g0,tol,pl0=lib.start_info(case); a=shapely.area(g0); nm=names[case]
    i,j=nm.index(x),nm.index(y); p=(min(i,j),max(i,j)); L=pl0[p]
    r=sorted(L/np.sqrt(min(a[a1],a[b1])) for (a1,b1),L in pl0.items()).index(L/np.sqrt(min(a[i],a[j])))
    print(case,x,y,round(L/1e3),round(L/np.sqrt(min(a[i],a[j])),2),"rank",r+1,"of",len(pl0))
