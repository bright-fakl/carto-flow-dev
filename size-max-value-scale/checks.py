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
if label == "after":
    from carto_flow.flow_cartogram import MorphOptions, morph_geometries

    morph = morph_geometries(list(states.geometry), states["p2020"].to_numpy(dtype=float), options=MorphOptions.preset_fast())
    morphed = states.set_geometry(gpd.GeoSeries(morph.get_geometry(), index=states.index, crs=states.crs))
    for name, gdf in [("plane", states), ("pre-morphed", morphed), ("Mercator", states.to_crs("EPSG:3857"))]:
        r = create_layout(gdf, "p2020", **ref(largest), show_progress=False)
        print("after radius km,", name, round(r.sizes.max() / 1e3, 2))
    miss = states.assign(p=states["p2020"].where(states["postal"] != "TX"))
    r = create_layout(miss, "p", **ref(largest), show_progress=False)
    print("after radius km, Texas missing", round(r.sizes.max() / 1e3, 2))
