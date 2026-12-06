import sys, os, json, numpy as np
sys.path.insert(0,"/home/fakl/carto-flow-dev/tile-quality")
sys.argv=["x","--none"]
import harness as H
from carto_flow.symbol_cartogram import TileLayout
for name in ["europe","asia","n-america","states"]:
    data=H.load(name)
    for label,(f0,kw) in {"connected, FOREIGN cost":("0",{"compactness":0.5,"components":"connected"}),"connected, no FOREIGN cost":("1",{"compactness":0.5,"components":"connected"}),"separate (reference)":("0",{"compactness":0.5})}.items():
        os.environ["PROTO"]="1"; os.environ["FOREIGN0"]=f0
        got,tr,dt,msgs=H.run(data,TileLayout(**kw)); m=H.measure(data,got,tr)
        print(f"{name:10s} {label:28s} kept {m['kept']}/{m['pairs']} false {m['false']:3d} split {m['split']}/{m['units']}",flush=True)
