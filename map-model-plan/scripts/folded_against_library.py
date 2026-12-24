from folded_regions import *
def both(lab,g,v,G,**k):
    g=g.copy(); g["v"]=np.asarray(v,float); run("model "+lab,g,v,G,**k)
    try: r=create_flow_cartogram(g,"v",projection="sphere",options=MorphOptions(show_progress=False,grid=G,**k)); e=r.get_errors(); print("  library",r.status,"mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),flush=True)
    except Exception as x: print("  library RAISED",repr(x)[:110],flush=True)
b=[box(l,65,l+10,75) for l in (0,10,20,30)]; g=gpd.GeoDataFrame(geometry=shapely.segmentize(b,1.),crs=4326); both("blocks",g,[1,1e5,1,1],32)
W=load_world(); w=W[(W.pop_est>0)&(W.continent!="Seven seas (open ocean)")&(W.gdp_md_est>0)].reset_index(drop=True)
for sd in range(4): both("random %d"%sd,w,np.random.default_rng(sd).lognormal(0,2.5,len(w)),64)
both("gdp",w,w.gdp_md_est,64,stall_patience=None,n_iter=5000); both("gdp",w,w.gdp_md_est,128,stall_patience=None,n_iter=5000); both("gdp",w,w.gdp_md_est,128)
