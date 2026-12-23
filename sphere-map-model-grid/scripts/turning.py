import numpy as np
from scipy.spatial.transform import Rotation as Ro
def to_pole(p):
    """rotation that puts the unit vector p on the north pole"""
    z=np.array([0,0,1.]); ax=np.cross(p,z); n=np.linalg.norm(ax); return Ro.from_rotvec(ax/n*np.arctan2(n,p@z))
