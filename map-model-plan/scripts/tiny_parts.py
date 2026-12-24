"""do result states share points: input-point count vs states, T-junctions in the bundled data; 426 with the model"""
from flow_common import *; from gridflow import _areas; import geopandas as gpd
from shapely.geometry import Polygon, box
import json,re
d=1e-5
for lab,xy in (("small ring, counterclockwise",[(0,-80),(d,-80),(0,-80+d)]),("clockwise",[(0,-80),(0,-80+d),(d,-80)]),("collapsed to a line",[(0,-80),(d,-80),(2*d,-80)]),("almost a line, wrong way",[(0,-80),(d,-80),(2*d,-80+1e-13)])):
    m=read(gpd.GeoDataFrame(geometry=[Polygon(xy)],crs=4326),True); a=_areas(m.points,m.a,m.b,m.reg,1,True)*RE**2 if len(m.a) else [0]; print(lab,"signed area m2 %.4g"%a[0],"read as %.4g"%(m.areas()[0]*RE**2 if len(m.a) else 0))
