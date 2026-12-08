import pickle, shapely
import lib
res = pickle.load(open(lib.H + "/proto_R.pkl", "rb"))
nm = list(lib.data()["sa"].name); b = nm.index("Brazil")
for k in (1.0, 0.9, 0.75):
    g = shapely.from_wkb(res[("R", "sa", True, k)][1])[b]
    print(k, [round(1 - g.buffer(-w).buffer(w).area / g.area, 3) for w in (50e3, 100e3, 150e3)])
