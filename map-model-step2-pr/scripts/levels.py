import warnings,sys; warnings.filterwarnings("ignore")
import numpy as np
from carto_flow.flow_cartogram import MorphOptions, LadderSpec, CartogramWorkflow
from carto_flow.data import load_world, load_us_census
W=load_world().to_crs("ESRI:54009")
states=load_us_census(population=True)
for lab,g,c,start in (("world",W,"pop_est",64),("world",W,"pop_est",96),("world",W,"pop_est",128),("world",W,"gdp_md_est",64),("states",states,"Population",32)):
    wf=CartogramWorkflow(g,c,projection=None,options=MorphOptions(show_progress=False,grid=LadderSpec(start,3),component_scaling="flow")); wf.morph()
    for k,r in enumerate(wf.results[1:]):
        e=r.get_errors(); print(lab,c,start,"level",k,r.status.value,r.niterations,"mean %.6f max %.4f"%(e.mean_error_pct,e.max_error_pct),"invalid",len(r.invalid_regions))
