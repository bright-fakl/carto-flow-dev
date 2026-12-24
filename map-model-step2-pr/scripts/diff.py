import sys,pickle,numpy as np
a,b=(pickle.load(open(p,"rb")) for p in sys.argv[1:3])
print(f"{'case':20s} {'status':10s} {'steps':>11s} {'vertices':>9s} {'same struct':11s} {'coord diff':>10s} {'err diff':>9s} {'other':>9s}  time main/new")
for k in a:
    x,y=a[k],b.get(k)
    if "error" in x or "error" in y: print(k,"ERROR",x.get("error"),"|",y.get("error")); continue
    same = x["status"]==y["status"] and x["n"]==y["n"]
    struct = x["types"]==y["types"] and len(x["rings"])==len(y["rings"]) and all(np.array_equal(p,q) for p,q in zip(x["rings"],y["rings"]))
    ext=max(np.ptp(x["geom"][-1],axis=0))
    cd=max((np.abs(p-q).max()/ext if p.shape==q.shape else np.inf) for p,q in zip(x["geom"],y["geom"])) if len(x["geom"])==len(y["geom"]) else np.inf
    ed=np.abs(np.array(x["errors"])-np.array(y["errors"])).max() if len(x["errors"])==len(y["errors"]) else np.inf
    other=0.0
    for key in ("landmarks","coords","probe_positions","landmark_area_scaling","coords_area_scaling"):
        if key in x: other=max(other,np.abs(x[key]-y[key]).max()/(1 if "scaling" in key else ext))
    if "internals" in x:
        for (r1,v1),(r2,v2) in zip(x["internals"],y["internals"]): other=max(other,np.abs(r1-r2).max()/np.abs(r1).max(),np.abs(v1-v2).max())
    lin = x["lineage"]==y["lineage"] and x["invalid"]==y["invalid"] and x["unresolved"]==y["unresolved"]
    print(f"{k:20s} {y['status']:10s} {x['n']:5d}/{y['n']:5d} {len(y['geom'][-1]):9d} {str(struct and lin):11s} {cd:10.1e} {ed:9.1e} {other:9.1e}  {x['time']:.2f}/{y['time']:.2f}"+("" if same else "  <-- STEPS/STATUS"))
