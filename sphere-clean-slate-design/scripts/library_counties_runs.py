import warnings; warnings.filterwarnings("ignore")
import sys; sys.argv=["x"]
from speed_runs import *; from overlap_measures import summary; import shapely
from carto_flow import create_flow_cartogram, MorphOptions
g=load_us_census(population=True,level="county")
for k in (dict(grid=1024),dict(grid=1024,validity="repair-crossings"),dict(grid=2048)):
    t=time.perf_counter(); o=create_flow_cartogram(g,"Population",options=MorphOptions(show_progress=False,**k)); t=time.perf_counter()-t; y=o.to_geodataframe(); m=read(y,False); e=o.get_errors(); print("library counties",k,"%.2fs"%t,o.status,"mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),"ring points",shapely.get_num_coordinates(g.geometry).sum(),shapely.get_num_coordinates(y.geometry).sum(),"crossings %d regions %d overlap %.5f%%"%summary(m,m.points),"invalid",len(o.invalid_regions),flush=True)
