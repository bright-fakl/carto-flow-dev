from softening_runs import *
lab="counties"; m,v=load(lab); flow_soft(m,v,False,maxstep=1)
for n,k in (("sharpen 1 x.6 step .4 theta .15",dict(soft=1.,sharpen=.6,dmax=.4,theta=.15)),("sharpen .3 x.6 theta .15",dict(soft=.3,sharpen=.6,theta=.15)),("plain theta .15",dict(theta=.15)),("sharpen .3 x.6 theta .07",dict(soft=.3,sharpen=.6,theta=.07))):
    for rep in (False,True): go(lab,n,m,v,rep,every=1000,**{**dict(maxstep=40),**k})
