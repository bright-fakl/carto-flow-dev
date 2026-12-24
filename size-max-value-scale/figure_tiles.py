"""Before/after figure and checks. Run with PYTHONPATH set to the source tree and a label: figure.py before|after DIR."""

import json
import sys
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_sample_cities, load_us_state_population, load_us_states, load_world
from carto_flow.symbol_cartogram import create_layout, create_symbol_cartogram

warnings.filterwarnings("ignore")


def ref(value):
    """The argument that names the reference value: size_max_value before the change, size_reference after."""
    return {"size_max_value" if sys.argv[1] == "before" else "size_reference": value}


label, out = sys.argv[1], sys.argv[2]

states = load_us_states().to_crs("EPSG:5070")
states = states[~states["postal"].isin(["AK", "HI"])]
pop = load_us_state_population().pivot(index="state_abbr", columns="year", values="population")
states = states.assign(p1900=states["postal"].map(pop[1900]), p2020=states["postal"].map(pop[2020]))
states = states[states["p1900"].notna() & states["p2020"].notna()]
largest = float(states[["p1900", "p2020"]].max().max())
results = {y: create_symbol_cartogram(states, f"p{y}", **ref(largest), layout="tiles", show_progress=False) for y in (1900, 2020)}
np.save(f"{out}/{label}_tiles.npy", np.array([results[y].symbols.geometry.to_wkb() for y in (1900, 2020)], dtype=object), allow_pickle=True)
states[["geometry"]].to_file(f"{out}/outline.gpkg")
for y, r in results.items():
    a = r.symbols.area.to_numpy()
    print(label, y, "rows", len(states), "largest radius km", round(np.sqrt(a.max() / np.pi) / 1e3, 1),
          "covered", round(a.sum() / states.area.sum(), 3))


def ratio(gdf, col, **kw):
    """Largest radius for the values over that for four times the values, both anchored on 4 x largest."""
    v = gdf[col].to_numpy(dtype=float)
    top = 4 * np.nanmax(v)
    a, b = (create_layout(gdf.assign(_v=v * f), "_v", **ref(top), show_progress=False, **kw).sizes for f in (1, 4))
    return float(np.round(a.max() / b.max(), 4))


