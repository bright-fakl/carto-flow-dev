"""Why crossings remain, and whether all states share their points."""
from repair_dense_runs import *
def why(lab,q,v,a,**k):
    t=time.perf_counter(); m,Y,h,i=flow_repair(q,v,True,total=a,**k); t=time.perf_counter()-t; c=crossing_pairs(m,Y); sc=np.sqrt(m.areas(Y).mean()); L=lambda P,e:np.linalg.norm(P[m.lo[e]]-P[m.hi[e]],axis=1)/sc
    A=m.areas(Y)/m.areas(m.points); r=[np.log(A[np.unique(m.reg[np.isin(m.inv,p)])]).min() for p in c]
    print(lab,k,"%.1fs"%t,"steps",len(h)-1,"max err %.1f"%P_(h[-1][1]),"added",i["added"],"left",len(c),"overlap %.5f%%"%overlap(m,Y),"| output edge length / region size, median %.1e, 90%% %.1e"%tuple(np.percentile(L(Y,np.unique(c)),[50,90])) if len(c) else "", "area factor of the region involved, median %.3g"%np.exp(np.median(r)) if len(c) else "",flush=True); return m,Y,i
if __name__=="__main__":
    D=data()
    if sys.argv[1]=="a":
        for lab in ("states coarse","world"):
            g,val,sph=D[lab]; m=read(g,sph); v=g[val].to_numpy(float); a=m.areas().sum(); q=prescale(m,v,False) if sph else m
            for k in (dict(),dict(theta=.2),dict(dmax=.3),dict(theta=.15,dmax=.3)):
                r=why(lab+(" prescale" if sph else ""),q,v,a,**k)
                if not k:
                    mm,Y,i=r; st=i["states"]; print("  common points in all states:",{len(s) for s in st},"area change of the input by the added points %.1e"%np.abs(mm.areas(st[0])/q.areas()-1).max(),"crossings per state",[len(crossing_pairs(mm,s)) for s in st],"halfway",[len(crossing_pairs(mm,(x+y)/2)) for x,y in zip(st,st[1:])],"direct first to last halfway",len(crossing_pairs(mm,(st[0]+st[-1])/2)))
            if sph:
                for k in (dict(),dict(theta=.15,dmax=.3)): why(lab+" plain",m,v,a,**k)
    else:
        g=load_us_census(population=True,level="county"); m=read(g,False); v=g["Population"].to_numpy(float)
        for k in (dict(theta=.35),dict(theta=.15),): why("counties",m,v,m.areas().sum(),every=100,rounds=5,**k)
