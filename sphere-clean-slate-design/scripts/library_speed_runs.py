import warnings; warnings.filterwarnings("ignore")
import time, sys, numpy as np
from model import *; from crossings import valid; from quick import errors
from carto_flow.data import *
from carto_flow import create_flow_cartogram, MorphOptions, LadderSpec
s=load_us_census(population=True); W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True); c=load_us_census(population=True,level="county")
def lib(lab,g,val,proj,sph,G,cs="none",rep=2,**k):
    o=MorphOptions(grid=G,component_scaling=cs,show_progress=False,**k)
    for _ in range(rep):
        t=time.perf_counter(); r=create_flow_cartogram(g,val,projection=proj,options=o); t=time.perf_counter()-t
    m=read(r.to_geodataframe(),sph); e=r.get_errors(); print("library",lab,G,cs,k,"%.2fs"%t,r.status,"mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),"crossings",valid(m,m.points),"invalid",len(r.invalid_regions),flush=True)
if sys.argv[1]=="w":
    for G in (256,512): 
        for cs in ("none","flow"): lib("world -2",w,"pop_est","sphere",True,G,cs)
else:
    lib("states",s,"Population",None,False,256)
    for G in (256,512,1024,2048,"auto"): lib("counties",c,"Population",None,False,G,rep=1)
