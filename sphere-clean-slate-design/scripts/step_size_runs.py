from speed_runs import *
s=load_us_census(population=True); W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True); a=sys.argv[1]
if a=="a":
    for k in (dict(theta=.35,dmax=2.),dict(theta=.35,dmax=1.5),dict(theta=.35,dmax=3.),dict(theta=.35,dmax=.5,order=3),dict(theta=.35,dmax=1.,order=3),dict(theta=.35,dmax=2.,soft=.02)): run("states",s,"Population",False,**k)
    for k in (dict(theta=.35,dmax=1.),dict(theta=.35,dmax=2.),dict(theta=.35,dmax=1.,soft=.02),dict(theta=.35,dmax=.6)): run("world -2",w,"pop_est",True,**k)
if a=="c":
    c=load_us_census(population=True,level="county")
    for k in (dict(theta=.5,dmax=1.),dict(theta=.35,dmax=1.),dict(theta=.35,dmax=2.)): run("counties",c,"Population",False,**k)
