from softening_runs import *
# run times with nothing else running
for lab,ths in (("states",(.2,1e-6)),("world",(.2,1e-6))):
    m,v=load(lab); flow_soft(m,v,False,maxstep=1)
    for th in ths:
        for rep in (False,True): go(lab,"soft 1 x.8 theta %g"%th,m,v,rep,soft=1.,sharpen=.8,theta=th)
    for rep in (False,True): go(lab,"plain",m,v,rep)
