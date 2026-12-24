import itertools
import pickle
import sys
import warnings

import numpy as np

from carto_flow.data import load_us_state_population, load_us_states, load_world
from carto_flow.symbol_cartogram.layouts import compute_symbol_sizes, prepare_layout_data

warnings.filterwarnings("ignore")
mode = sys.argv[1]
states = load_us_states().to_crs("EPSG:5070")
pop = load_us_state_population().pivot(index="state_abbr", columns="year", values="population")
states = states.assign(p=states["postal"].map(pop[2020]).fillna(1e5))
world = load_world().to_crs("EPSG:6933")
world = world.assign(p=np.random.default_rng(0).lognormal(8, 2, len(world)))
rng = np.random.default_rng(1)
out = {}
for name, base in [("states", states), ("world", world)]:
    n = len(base)
    base = base.assign(n=rng.integers(0, 5, n), g=rng.integers(0, 6, n))
    nulls = base.copy()
    nulls.loc[nulls.index[::7], "p"] = np.nan
    zeros = base.assign(p=0.0)
    for (data, gdf), size, scale, ref, clip, extra, pre in itertools.product(
        [("full", base), ("nulls", nulls), ("zeros", zeros)],
        ["p", None], ["sqrt", "linear", "log"], ["max", "mean", 5e6, 3000.0], [True, False],
        [{}, {"tile_count": "n"}, {"tile_count": "n", "tile_size_expansion": "shared"}, {"group_by": "g"}], [False, True],
    ):
        if pre and (name == "world" or scale != "sqrt" or not clip or data == "zeros"):
            continue
        d = prepare_layout_data(gdf, size, size_scale=scale, size_reference=ref, size_clip=clip, pre_scale=pre, **extra)
        out[(name, data, size, scale, ref, clip, str(extra), pre)] = tuple(
            None if a is None else a.tobytes() for a in (d.sizes, d.sizes_G, d.positions)
        )
low = {}
v = rng.lognormal(3, 2, 200) * rng.choice([-1, 1], 200)
for scale, unit, number, clip in itertools.product(["sqrt", "linear", "log"], [1.0, 3.7, 1234.5], [None, 7.0, 500.0], [True, False]):
    if mode == "old":
        r = compute_symbol_sizes(v, scale, target_max_size=unit, size_max_value=number, size_clip=clip)
    else:
        r = compute_symbol_sizes(v, scale, size_reference="max" if number is None else number, unit_size=unit, size_clip=clip)
    low[(scale, unit, number, clip)] = r.tobytes()
pickle.dump((out, low), open(sys.argv[2], "wb"))
