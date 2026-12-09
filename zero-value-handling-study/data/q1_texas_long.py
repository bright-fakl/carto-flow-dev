import warnings, json, numpy as np, shapely
from carto_flow import data
from carto_flow.flow_cartogram import create_flow_cartogram, MorphOptions
warnings.simplefilter("ignore")
S = data.load_us_census(population=True).reset_index(drop=True)
zi = int(np.where(S["State Name"] == "Texas")[0][0])
S["Population"] = S["Population"].astype(float); S.loc[zi, "Population"] = 0.0
out = {}
for tag, kw in (("grid256_n2000", dict(grid=256, n_iter=2000, stall_patience=None)), ("grid256_n2000_areatol", dict(grid=256, n_iter=2000, area_tol_cells=0.5))):
    c = create_flow_cartogram(S, "Population", options=MorphOptions(show_progress=False, **kw))
    a = shapely.area(np.asarray(c.last.geometry, dtype=object))
    out[tag] = dict(status=c.status.value, iterations=int(c.niterations), zero_area=float(a[zi]), max_log=float(c.last.errors.max_log_error),
                    others=float(np.delete(np.abs(c.last.errors.log_errors), zi).max()), invalid=[int(i) for i in c.invalid_regions])
    print(tag, out[tag], flush=True)
json.dump(out, open("/home/fakl/carto-flow-dev/zero-value-handling-study/data/q1_texas_long.json", "w"))
