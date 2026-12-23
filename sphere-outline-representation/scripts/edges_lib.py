"""Edge definitions and the area of a ring without a closure along a pole."""
import numpy as np

FOUR_PI = 4 * np.pi

def unit(lon, z):
    c = np.sqrt(1 - z**2)
    return np.stack([c * np.cos(lon), c * np.sin(lon), z], -1)

def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi

def edge_points(lon, z, kind, t):
    """Points (len(lon), len(t)) along every edge, as lon and z."""
    l1, z1 = np.roll(lon, -1), np.roll(z, -1)
    dl = wrap(l1 - lon)
    T = t[None, :]
    if kind == "equal-area":
        return lon[:, None] + T * dl[:, None], z[:, None] + T * (z1 - z)[:, None]
    if kind == "lon-lat":
        a, b = np.arcsin(z), np.arcsin(z1)
        return lon[:, None] + T * dl[:, None], np.sin(a[:, None] + T * (b - a)[:, None])
    p, q = unit(lon, z), unit(l1, z1)
    om = np.arccos(np.clip((p * q).sum(1), -1, 1))
    so = np.where(om > 1e-9, np.sin(om), 1.0)
    u = np.where((om > 1e-9)[:, None], np.sin((1 - T) * om[:, None]) / so[:, None], 1 - T)
    v = np.where((om > 1e-9)[:, None], np.sin(T * om[:, None]) / so[:, None], T)
    x = u[..., None] * p[:, None] + v[..., None] * q[:, None]
    x /= np.linalg.norm(x, axis=2)[..., None]
    return np.arctan2(x[..., 1], x[..., 0]), np.clip(x[..., 2], -1, 1)

def area(lon, z):
    """Area left of the ring on the unit sphere, modulo 4 pi: no closure along a pole, no turns."""
    dl = wrap(np.roll(lon, -1) - lon)
    return np.sum((1 - 0.5 * (z + np.roll(z, -1))) * dl) % FOUR_PI

def near(a):
    return (a + 2 * np.pi) % FOUR_PI - 2 * np.pi
