import sys, pickle, os, warnings
W='/home/fakl/carto-flow/.claude/worktrees/agent-a11787be78b5ff51f'
sys.path.insert(0, W+'/src')
warnings.filterwarnings('ignore')
import numpy as np, geopandas as gpd, shapely
import carto_flow.data as ex
import carto_flow.flow_cartogram as flow
from carto_flow.geo_utils import densify_coverage
H=os.path.dirname(os.path.abspath(__file__))
def build():
    world=ex.load_world()
    sa=world[world.continent=="South America"].to_crs("ESRI:102033").reset_index(drop=True)
    sa["one"]=1.0
    dense=densify_coverage(sa,max_segment_length=25_000)
    eq=flow.create_flow_cartogram(dense,"one",options=flow.MorphOptions(show_progress=False)).to_geodataframe()
    us=ex.load_us_census()
    print(us.columns.tolist())
    eu=world[(world.continent=="Europe")&(world.name!="Russia")].to_crs("EPSG:3035").reset_index(drop=True)
    return {"sa":eq,"us":us,"eu":eu,"sa_in":sa}
def get():
    p=H+'/data.pkl'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    d=build(); pickle.dump(d,open(p,'wb')); return d
if __name__=="__main__":
    d=get()
    for k,v in d.items(): print(k,len(v),v.crs, v.columns.tolist()[:8])
