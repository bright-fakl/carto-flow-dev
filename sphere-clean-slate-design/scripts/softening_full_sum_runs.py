from softening_runs import *
# plain full sum: smaller steps, more points
lab=sys.argv[1]; m0,v=load(lab); L=np.ptp(m0.points) if lab!="world" else 1.
A=m0.areas().mean()**.5
for h in (None,)+((.004,.0015) if lab=="world" else (.0006,.0003)):
    m=m0 if h is None else dense(m0,h*L)
    for d in ((1.,.3,.1) if h is None else (.1,)):
        go(lab,"full sum, step %g, %s"%(d,"input points" if h is None else "points at most %g"%h),m,v,False,theta=1e-6,dmax=d,maxstep=250)
    if h is None: go(lab,"full sum, step .1, repair",m,v,True,theta=1e-6,dmax=.1,maxstep=250)
