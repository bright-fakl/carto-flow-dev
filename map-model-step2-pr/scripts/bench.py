import sys,time,warnings,resource,tracemalloc; warnings.filterwarnings("ignore")
from carto_flow import create_flow_cartogram
from carto_flow.flow_cartogram import MorphOptions, LadderSpec
from carto_flow.data import load_us_census, load_world
case=sys.argv[1]; kw={}
if case.startswith("states"): g,c=load_us_census(population=True),"Population"
elif case.startswith("counties"): g,c=load_us_census(population=True,level="county"),"Population"
else: g,c=load_world().to_crs("ESRI:54009"),"pop_est"
if "flow" in case: kw=dict(component_scaling="flow")
if "crossings" in case: kw=dict(validity="repair-crossings")
if "quadtree" in case: kw=dict(validity="repair-quadtree",grid=128)
o=MorphOptions(show_progress=False,**kw)
run=lambda:create_flow_cartogram(g,c,projection=None,options=o)
run()
n=2 if ("counties" in case or "world-flow"==case) else 7
ts=[]
for _ in range(n): t=time.perf_counter(); run(); ts.append(time.perf_counter()-t)
rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
tracemalloc.start(); r=run(); cur,peak=tracemalloc.get_traced_memory()
print(f"{case:18s} time {min(ts):.3f} s  peak rss {rss:.0f} MB  traced peak {peak/2**20:.1f} MB")
