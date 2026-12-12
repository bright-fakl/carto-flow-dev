"""Prototype: choose the density outside and on the coasts so that the flow solver keeps outlines.

A "body" is a connected set of land cells of the density grid. The velocity potential inside a body is set to
pure scaling (at the rate its total area asks for) plus a drift (the mean of the normal solver's velocity over the
body) plus an internal part that moves the borders inside the body without any flow through its coast. In the water
the potential is harmonic, with one free constant per body. The density that produces this potential is its
Laplacian. It is handed to the unchanged flow solver through MorphOptions(density_mod=...).

Inside a body the density is unchanged, so every region asks for the same area change as in the normal morph.
Only the coast cells and nothing else in the water carry the designed extra density.
"""

from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.sparse.linalg import spsolve

from carto_flow.flow_cartogram.density import DensityModulator
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW


def _periodic_second_difference(n, h):
    T = sp.diags([1.0, -2.0, 1.0], [-1, 0, 1], (n, n), format="lil")
    T[0, n - 1] = 1.0
    T[n - 1, 0] = 1.0
    return T.tocsr() / h**2


class DesignedDensity(DensityModulator):
    """Blend the density with the designed one; ``weight`` 0 is the normal morph, 1 keeps outlines."""

    def __init__(self, weight: float = 1.0, collar: int = 2, clearance: float = 6.0):
        self.weight = weight
        self.clearance = clearance  # of two bodies closer than this (in cells) the smaller one morphs freely
        self.collar = collar  # width in cells of the strip of water that moves with the body
        self._cache = None

    def _setup(self, grid):
        ny, nx = grid.X.shape
        if self._cache is None or self._cache[0] is not grid:
            lap = sp.kron(sp.eye(ny), _periodic_second_difference(nx, grid.dx)) + sp.kron(
                _periodic_second_difference(ny, grid.dy), sp.eye(nx)
            )
            self._cache = (grid, lap.tocsr(), VelocityComputerFFTW(grid))
        return self._cache[1], self._cache[2]

    def potential(self, rho, grid, mask):
        """The designed velocity potential and the body label of every cell (0 is water)."""
        lap, computer = self._setup(grid)
        land = mask >= 0
        # a body is the land plus a narrow strip of water, so that coast points do not see the jump in velocity
        # Strips of two bodies never join: where they would meet, the water stays free between them.
        eight = np.ones((3, 3))
        labels, n_bodies = ndimage.label(land, structure=eight)
        if self.collar and land.any():
            _, (row, col) = ndimage.distance_transform_edt(~land, return_indices=True)
            wide = ndimage.binary_dilation(land, iterations=self.collar)
            nearest = np.where(wide, labels[row, col], 0)
            high = ndimage.maximum_filter(nearest, 3)
            low = -ndimage.maximum_filter(np.where(wide, -nearest, -n_bodies - 1), 3)
            body_mask = land | (wide & (high == nearest) & (low == nearest))
            labels = np.where(body_mask, nearest, 0)
        else:
            body_mask = land
        if self.clearance and n_bodies > 1:
            edge = land & ~ndimage.binary_erosion(land)
            at = np.argwhere(edge)
            of = ndimage.label(land, structure=eight)[0][edge]
            pairs = cKDTree(at).query_pairs(self.clearance, output_type="ndarray")
            a, b = of[pairs[:, 0]], of[pairs[:, 1]]
            a, b = a[a != b], b[a != b]
            size = np.bincount(labels.ravel(), minlength=n_bodies + 1)
            drop = np.unique(np.where(size[a] < size[b], a, b))
            keep = np.setdiff1d(np.arange(1, n_bodies + 1), drop)
            renumber = np.zeros(n_bodies + 1, dtype=int)
            renumber[keep] = np.arange(1, keep.size + 1)
            labels, n_bodies = renumber[labels], keep.size
            body_mask = labels > 0
            land = land & body_mask  # the cells of a free body are solved like water
        if not land.any() or body_mask.all():
            return None, labels
        f = rho - rho.mean()
        vx, vy = computer.compute(rho)

        cells = np.flatnonzero(body_mask)
        body = labels.ravel()[cells] - 1
        on_land = land.ravel()[cells]
        count = np.bincount(body[on_land], minlength=n_bodies)

        def mean(a):
            return np.bincount(body[on_land], a.ravel()[cells][on_land], minlength=n_bodies) / count

        x, y = grid.X.ravel()[cells], grid.Y.ravel()[cells]
        rate = mean(f)  # divergence that gives the body its total area change
        cx, cy, dx_, dy_ = mean(grid.X), mean(grid.Y), mean(vx), mean(vy)
        rx, ry = x - cx[body], y - cy[body]
        scaling = rate[body] / 4 * (rx**2 + ry**2) + dx_[body] * rx + dy_[body] * ry

        # internal part: moves borders inside a body, no flow through the coast (Neumann problem)
        index = -np.ones(land.size, dtype=int)
        index[cells] = np.arange(cells.size)
        index = index.reshape(land.shape)
        i, j, w = [], [], []
        for a, b, h in ((index[:, :-1], index[:, 1:], grid.dx), (index[:-1, :], index[1:, :], grid.dy)):
            edge = (a >= 0) & (b >= 0)
            i.append(a[edge])
            j.append(b[edge])
            w.append(np.full(edge.sum(), 1 / h**2))
        # cells of a body that touch only at a corner are joined, or the Neumann problem would be singular
        nw, ne, sw, se = index[:-1, :-1], index[:-1, 1:], index[1:, :-1], index[1:, 1:]
        for a, b, o1, o2 in ((nw, se, ne, sw), (ne, sw, nw, se)):
            edge = (a >= 0) & (b >= 0) & (o1 < 0) & (o2 < 0)
            i.append(a[edge])
            j.append(b[edge])
            w.append(np.full(edge.sum(), 1 / (grid.dx**2 + grid.dy**2)))
        i, j, w = np.concatenate(i), np.concatenate(j), np.concatenate(w)
        adjacency = sp.coo_matrix((np.r_[w, w], (np.r_[i, j], np.r_[j, i])), (cells.size, cells.size)).tocsr()
        neumann = sp.diags(np.asarray(adjacency.sum(1)).ravel()) - adjacency
        pin = np.zeros(cells.size)
        pin[np.unique(body, return_index=True)[1]] = 1 / grid.dx**2
        internal = spsolve((neumann + sp.diags(pin)).tocsc(), -np.where(on_land, f.ravel()[cells] - rate[body], 0.0))

        known = np.zeros(land.size)
        known[cells] = scaling + internal

        # unknowns: the water cells and one constant per body (that of the first body is fixed at 0)
        water = np.flatnonzero(~body_mask)
        rows = np.r_[water, cells[body > 0]]
        cols = np.r_[np.arange(water.size), water.size + body[body > 0] - 1]
        P = sp.csr_matrix((np.ones(rows.size), (rows, cols)), (land.size, water.size + n_bodies - 1))
        system = (P.T @ lap @ P).tocsc()
        u = spsolve(system, P.T @ (f.ravel() - lap @ known))
        return (P @ u + known).reshape(land.shape), labels

    def __call__(self, density, grid, mask, target_density):
        phi, _ = self.potential(density, grid, mask)
        if phi is None:
            return density
        lap, _ = self._setup(grid)
        designed = (lap @ phi.ravel()).reshape(density.shape) + density.mean()
        return (1 - self.weight) * density + self.weight * designed
