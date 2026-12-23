from speed_runs import *
W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
for k in (dict(theta=.35,dmax=2.),dict(theta=.35,dmax=.6),dict(theta=.35,dmax=1.,soft=.02)): run("world -2",w,"pop_est",True,**k)
