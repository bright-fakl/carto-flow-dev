from softening_runs import *
for lab in ("world","states"):
    m,v=load(lab); flow_soft(m,v,False,maxstep=1)
    for th in (.35,.2,.1):
        for s,q,d in ((1.,.8,1.),(1.,.6,.4)):
            for rep in (False,True): go(lab,"sharpen %g x%g step %g theta %g"%(s,q,d,th),m,v,rep,soft=s,sharpen=q,dmax=d,maxstep=60,theta=th)
    for rep in (False,True): go(lab,"plain theta .1",m,v,rep,theta=.1)
