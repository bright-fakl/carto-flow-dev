from speed_runs import *
s=load_us_census(population=True)
if sys.argv[1]=="a":
    for k in (dict(theta=.5),dict(theta=.35),dict(theta=.2),dict(theta=1e-6)): run("states",s,"Population",False,dmax=1.,**k)
else:
    for k in (dict(theta=.5,soft=.005),dict(theta=.5,soft=.01),dict(theta=.5,soft=.02),dict(theta=.5,soft=.04),dict(theta=.35,soft=.02),dict(theta=.35,soft=.04),dict(theta=.35,soft=.08)): run("states",s,"Population",False,dmax=1.,**k)
