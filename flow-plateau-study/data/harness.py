"""Harness: instrumented StepController variants for the flow plateau study (issue 202)."""
import time

import carto_flow.flow_cartogram.algorithm as alg
import carto_flow.flow_cartogram.stepsize as ss
import geopandas as gpd
import numpy as np
from carto_flow.data import load_us_census
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram


def load(name):
    if name == "states":
        gdf = load_us_census(population=True, contiguous_only=True)
    else:
        gdf = load_us_census(level="congressional_district", population=True, contiguous_only=True, simplify=1000)
    gdf = gdf.reset_index(drop=True)
    return gpd.GeoDataFrame(
        {"ID": [f"R{i}" for i in range(len(gdf))], "value": gdf["Population"].to_numpy()},
        geometry=gdf.geometry,
        crs=gdf.crs,
    )


class Base(ss.StepController):
    """Original controller plus a recorder of the signed log2 errors, the fraction and the share per iteration."""

    log = None

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.errs, self.fracs, self.shares = [], [], []
        Base.log = self

    def update(self, log_errors, score):
        self.errs.append(np.array(log_errors, dtype=np.float32))
        super().update(log_errors, score)
        self.shares.append(float(np.any(self._recent, axis=0).mean()))
        self.fracs.append(self.current(10**9))


class Floor(Base):
    """Original shrink rule with another floor."""

    floor = 0.125

    def update(self, log_errors, score):
        ss.FLOOR = self.floor
        try:
            super().update(log_errors, score)
        finally:
            ss.FLOOR = 0.125


class Prop(Base):
    """Step fraction proportional to the max |log2 error|; optionally capped by the original rule."""

    k = 30.0
    lo = 1e-4
    combine = False

    def current(self, step):
        if not self.enabled:
            return 1.0
        e = getattr(self, "_emax", None)
        f = 1.0 if e is None else min(1.0, max(self.lo, self.k * e))
        if self.combine:
            f = min(f, super().current(step))
        return f

    def update(self, log_errors, score):
        self._emax = float(np.max(np.abs(log_errors)))
        super().update(log_errors, score)


class Grow(Base):
    """Original shrink rule, lower floor, and the fraction grows back when few regions are inverted."""

    floor = 1e-3
    grow = 1.15
    low = 0.1

    def update(self, log_errors, score):
        f0 = self.fraction
        ss.FLOOR = self.floor
        try:
            super().update(log_errors, score)
        finally:
            ss.FLOOR = 0.125
        share = self.shares[-1]
        if share <= self.low and self.fraction >= f0 and self._pause == 0:
            self.fraction = min(1.0, self.fraction * self.grow)
        self.fracs[-1] = self.current(10**9)


def run(gdf, n, ctl=Base, dt=0.2, adaptive=True, recompute_every=10, grid=256, **kw):
    alg.StepController = ctl
    opts = MorphOptions(
        n_iter=n,
        mean_tol=1e-6,
        max_tol=1e-6,
        stall_patience=None,
        show_progress=False,
        dt=dt,
        adaptive_dt=adaptive,
        recompute_every=recompute_every,
        grid=grid,
        **kw,
    )
    t = time.perf_counter()
    res = create_flow_cartogram(gdf, "value", options=opts)
    sec = time.perf_counter() - t
    out = res.to_geodataframe(include_errors=False, include_density=False).geometry
    tgt = gdf["value"].to_numpy() / gdf["value"].sum() * out.area.sum()
    err = np.abs(out.area.to_numpy() / tgt - 1)
    return dict(seconds=sec, max_pct=float(err.max() * 100), mean_pct=float(err.mean() * 100), best_iteration=res.best_iteration), res


class Phys(Base):
    """Physical step: no normalization by the fastest point; the step is dt * cell * (field speed / initial field speed).

    ``s`` is the speed (relative to the initial field maximum) below which the step becomes proportional to the field;
    above it the fastest point moves ``dt`` cells as before. ``s = 1`` is the pure physical step.
    Shrinking of the original rule is controlled by ``shrink``.
    """

    s = 1.0
    shrink = False

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.enabled = self.shrink

    def speed_factor(self, max_v):
        return 1.0 / max(max_v, self.s)

    def update(self, log_errors, score):
        self.errs.append(np.array(log_errors, dtype=np.float32))
        if self.shrink:
            super(Base, self).update(log_errors, score)
            self.shares.append(float(np.any(self._recent, axis=0).mean()))
        else:
            self.shares.append(0.0)
        self.fracs.append(self.current(10**9))
        self.vlog = getattr(self, "vlog", [])


def make(cls, **attrs):
    return type(cls.__name__ + "_" + "_".join(f"{k}{v}" for k, v in attrs.items()), (cls,), attrs)
