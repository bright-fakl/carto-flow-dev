"""The library's morph with the density field built from the closed outline of the land.

Water gaps narrower than 2r are filled on the grid with the density of the nearest region, so the velocity field comes
from a simpler outline; the vertices that move are the input's. The library is patched from outside.
Arguments: case (us, world), grid. Writes outline_{case}_{grid}.pkl.
"""
import pickle, sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
from scipy.ndimage import binary_dilation, distance_transform_edt
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
import geopandas as gpd
import bench as b, make_figures as M
from run_comb_lib import shapes

RADII = {"world": (0, 100e3, 300e3, 1000e3), "us": (0, 50e3, 150e3, 400e3)}
original = algorithm.compute_density_field_from_geometries


def closed_field(radius, scale="land", record=None):
    """scale: "land" gives filled cells the region's density over its real area; "footprint" its value over the filled
    area; "excess" keeps the region's total excess over the mean density, spread over the filled area."""
    def field(geoms, values, grid, target, **kwargs):
        rho, mask = original(geoms, values, grid, target, **kwargs)
        land = mask >= 0
        spacing = (grid.dy, grid.dx)
        dilated = distance_transform_edt(~land, sampling=spacing) <= radius
        closed = (distance_transform_edt(dilated, sampling=spacing) > radius) | land
        # water inside the outline, and the coast cells there, which the rasterizer mixes with the mean
        fill = closed & (~land | binary_dilation(~land))
        nearest = distance_transform_edt(~land, sampling=spacing, return_distances=False, return_indices=True)
        density = np.asarray(values, float) / shapely.area(np.asarray(geoms, dtype=object))
        owner = np.where(land, mask, mask[nearest[0], nearest[1]])
        n = len(density)
        ratio = np.bincount(mask[land], minlength=n) / np.maximum(np.bincount(owner[closed], minlength=n), 1)
        if scale == "footprint":
            density = density * ratio
        elif scale == "excess":
            density = target + (density - target) * ratio
        rho[fill] = density[owner[fill]]
        if record is not None:
            record.append((list(geoms), land.copy(), (closed & ~land), owner.copy(), grid, ratio))
        return rho, mask

    return field


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    case, grid = sys.argv[1], int(sys.argv[2])
    C = next(iter(b.load(case)))
    frame = gpd.GeoDataFrame({"v": C["values"]}, geometry=list(C["geoms"]))
    results = {}
    for r in RADII[case]:
        algorithm.compute_density_field_from_geometries = closed_field(r) if r else original
        start = time.perf_counter()
        cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=grid, n_iter=2000, show_progress=False))
        out = list(cart.get_geometry())
        err = cart.get_errors()
        info = dict(status=str(cart.status).split(".")[-1], iterations=cart.last.iteration, max_err=err.max_error_pct,
                    mean_err=err.mean_error_pct, seconds=time.perf_counter() - start,
                    invalid=sum(not x.is_valid for x in out), overlap=100 * M.overlap(out)[0], shapes=shapes(C, out))
        print(f"{case} {grid} r={r / 1e3:4.0f} km {info['status']:10s} it {info['iterations']:4d} mean {info['mean_err']:.3g} "
              f"max {info['max_err']:.3g} invalid {info['invalid']} overlap {info['overlap']:.2g}% {info['seconds']:.0f} s "
              f"{ {k: v for k, v in info['shapes'].items()} }", flush=True)
        results[r] = (out, info)
    pickle.dump(results, open(f"outline_{case}_{grid}.pkl", "wb"))
