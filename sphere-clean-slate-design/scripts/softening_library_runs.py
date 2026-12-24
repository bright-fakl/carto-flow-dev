from library_reference import *; import json
s=load_us_census(population=True); W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True); c=load_us_census(population=True,level="county")
for lab,g,val,sph,G,k in (("states",s,"Population",False,256,{}),("states",s,"Population",False,512,{}),("world",w,"pop_est",True,256,{}),("world",w,"pop_est",True,512,{}),("world",w,"pop_est",True,1024,{}),("counties",c,"Population",False,1024,{})):
    r=lib(lab,g,val,sph,G,**k); y=r.to_geodataframe(); m=read(y,sph); v=g[val].to_numpy(float); A=m.areas(); T=v/v.sum()*A.sum(); from quick import errors; e=errors(A,T); print("  median %.3f %%, mean %.2f, max %.1f"%tuple((2**x-1)*100 for x in (np.median(e),e.mean(),e.max())),flush=True)
