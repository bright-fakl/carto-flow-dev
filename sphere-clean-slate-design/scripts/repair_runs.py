import warnings; warnings.filterwarnings("ignore")
import sys, time, numpy as np, shapely
from repair import *; from component_runs import prescale
from carto_flow.data import *
P_=lambda e:(2**e-1)*100
def data():
    s=load_us_census(population=True); W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True); D={}
    D["states"]=(s,"Population",False)
    q=s.copy(); q["geometry"]=shapely.coverage_simplify(np.asarray(s.geometry),20e3); D["states coarse"]=(q,"Population",False)
    D["world"]=(w,"pop_est",True); q=w.copy(); q["geometry"]=shapely.coverage_simplify(np.asarray(w.geometry),1.); D["world coarse"]=(q,"pop_est",True)
    return D
if __name__=="__main__":
    D=data()
    for lab,(g,val,sph) in D.items():
        m=read(g,sph); v=g[val].to_numpy(float); a=m.areas().sum(); print(lab,"points",len(m.points),"input",summary(m,m.points),flush=True)
        for pre in (False,True):
            q=prescale(m,v,False) if pre else m
            for rep in (False,True):
                for soft in (0.,.02):
                    if soft and not rep and pre: continue
                    t=time.perf_counter(); mm,Y,h,i=flow_repair(q,v,rep,total=a,soft=soft); t=time.perf_counter()-t
                    print(" ",lab,"prescale" if pre else "plain","repair" if rep else "check","soft" if soft else "","%.2fs (repair %.2f)"%(t,i["repair_s"]),"steps",len(h)-1,"mean/max %.2f/%.1f"%tuple(P_(h[-1])),"added",i["added"],"crossings %d regions %d overlap %.5f%%"%summary(mm,Y),"log",i["log"][-3:],flush=True)
