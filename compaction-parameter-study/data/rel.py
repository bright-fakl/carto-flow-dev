from analyze import *
import numpy as np
for case in ("sa","us","eu"):
    g0,tol,pl0=lib.start_info(case); a=shapely.area(g0); nm=names[case]
    rows=sorted(((L/np.sqrt(min(a[i],a[j])),f"{nm[i][:6]}-{nm[j][:6]}",L/1e3) for (i,j),L in pl0.items()))[:6]
    print(case,[(round(r,2),n,round(l)) for r,n,l in rows])
