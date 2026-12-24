from softening_runs import *
# start soft then sharpen: a few settings, and with more points
for lab in ("world","states"):
    m0,v=load(lab); md=dense(m0,.0025 if lab=="world" else .0006*np.ptp(m0.points)); flow_soft(m0,v,False,maxstep=1)
    for n,m in (("",m0),(" dense",md)):
        for s,q in ((.3,.6),(.3,.8),(1.,.6),(1.,.8)):
            for d in (1.,.4):
                if n and (q==.8 or d<1): continue
                for rep in (False,True): go(lab,"sharpen %g x%g step %g%s"%(s,q,d,n),m,v,rep,soft=s,sharpen=q,dmax=d,maxstep=60)
        if n:
            for rep in (False,True): go(lab,"plain"+n,m,v,rep,maxstep=60)
