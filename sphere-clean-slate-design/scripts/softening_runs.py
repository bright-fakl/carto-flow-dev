import warnings; warnings.filterwarnings("ignore")
import sys, time, json, numpy as np
from repair_runs import data; from repair_dense_runs import dense; from softened_flow import *; from carto_flow.data import *
P_=lambda e:(2**e-1)*100
def load(lab):
    if lab=="counties": g=load_us_census(population=True,level="county"); return read(g,False),g["Population"].to_numpy(float)
    g,val,sph=data()[lab]; return read(g,sph),g[val].to_numpy(float)
def med(m,Y,v,a):
    A=m.areas(Y); return P_(np.median(errors(A,v/v.sum()*a)))
def go(lab,name,m,v,rep,**k):
    a=m.areas().sum(); k={**dict(maxstep=40),**k}; t=time.perf_counter(); mm,Y,h,i=flow_soft(m,v,rep,**k); t=time.perf_counter()-t; c=summary(mm,Y); e=P_(h[-1]); ok=h[-1][0]<np.log2(1.05) and h[-1][1]<np.log2(1.1)
    d=dict(data=lab,variant=name,repair=rep,seconds=round(t,2),steps=len(h)-1,converged=bool(ok),median=round(med(mm,Y,v,a),3),mean=round(e[0],2),max=round(e[1],1),points=len(mm.points),added=i["added"],crossings=c[0],regions=c[1],overlap=round(float(c[2]),5)); print(json.dumps(d),flush=True)
if __name__=="__main__":
    lab=sys.argv[1]; m,v=load(lab); print(lab,len(m.points),"input crossings",summary(m,m.points),flush=True); flow_soft(m,v,False,maxstep=1)
    V=[("plain",{})]+[("fixed %g"%s,dict(soft=s)) for s in (.01,.02,.05,.1)]+[("edge %g"%s,dict(local=s)) for s in (.5,1.,2.)]+[("region %g"%s,dict(region=s)) for s in (.02,.05,.1)]+[("sharpen .1",dict(soft=.1,sharpen=.6)),("sharpen .3",dict(soft=.3,sharpen=.6))]
    if lab=="counties": V=[V[i] for i in (0,2,3,6,9,11)]; 
    for n,k in V:
        for rep in (False,True): go(lab,n,m,v,rep,**k,**(dict(theta=.35) ))
