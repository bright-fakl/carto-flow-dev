"""Africa (countries of the bundled world map) in an Albers equal-area projection -> data/africa.pkl."""
import pickle

import shapely

import lib2  # noqa: F401  (sets sys.path)
import carto_flow.data as ex

world = ex.load_world()
af = world[world.continent == "Africa"].to_crs("ESRI:102022").reset_index(drop=True)
af["geometry"] = shapely.make_valid(af.geometry.values)
print(len(af), af.name.tolist())
pickle.dump(af, open(lib2.H + "/data/africa.pkl", "wb"))
