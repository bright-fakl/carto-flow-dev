from softening_runs import *
lab="counties"; m,v=load(lab); print(len(m.points),flush=True); flow_soft(m,v,False,maxstep=1)
for n,k in (("plain",{}),("sharpen .3 x.6",dict(soft=.3,sharpen=.6)),("sharpen 1 x.6 step .4",dict(soft=1.,sharpen=.6,dmax=.4)),("fixed .05",dict(soft=.05)),("region .1",dict(region=.1)),("edge 1",dict(local=1.)),("sharpen .3 x.6 theta .15",dict(soft=.3,sharpen=.6,theta=.15)),("sharpen 1 x.6 step .4 theta .15",dict(soft=1.,sharpen=.6,dmax=.4,theta=.15))):
    for rep in (False,True): go(lab,n,m,v,rep,every=1 if rep and "theta" not in n else 1000,**{**dict(maxstep=30),**k})
