import time
from data import *
from carto_flow import compact_coverage
d=get()
for k in ("sa","us","eu"):
    t=time.time(); o=compact_coverage(d[k]); print(k,time.time()-t)
t=time.time(); o=compact_coverage(d["sa"]); print("again",time.time()-t)
