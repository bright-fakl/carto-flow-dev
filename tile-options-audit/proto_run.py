import sys, os, json, warnings, numpy as np
sys.path.insert(0,"/home/fakl/carto-flow-dev/tile-quality")
sys.argv=["x","--none"]
import harness as H
from carto_flow.symbol_cartogram import TileLayout
cases=sys.argv[1:] if False else os.environ.get("CASES","states,europe,africa,asia,s-america,n-america").split(",")
configs=json.loads(os.environ["CONFIGS"])
for name in cases:
    data=H.load(name)
    for label,(proto,kw) in configs.items():
        os.environ["PROTO"]=str(proto)
        got,tr,dt,msgs=H.run(data,TileLayout(**kw))
        m=H.measure(data,got,tr)
        print(f"{name:10s} {label:22s} kept {m['kept']}/{m['pairs']} false {m['false']:3d} lone {m['lone']:2d} holes {m['holes']}({m['land_holes']}) split {m['split']}/{m['units']} stray {m['stray']} {dt:5.1f}s",flush=True)
