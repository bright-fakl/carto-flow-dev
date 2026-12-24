from softening_runs import *
# sharpen with the full sum; what remains
for lab in ("world","states"):
    m,v=load(lab)
    for s,q,d in ((.3,.6,1.),(1.,.6,.4),(1.,.8,1.)):
        for rep in ((False,True) if lab=="world" else (False,)): go(lab,"full sum sharpen %g x%g step %g"%(s,q,d),m,v,rep,soft=s,sharpen=q,dmax=d,maxstep=60,theta=1e-6)
g,val,_=data()["world"]; m,v=load("world")
for name,k in (("plain",{}),("sharpen 1 x.6 step .4",dict(soft=1.,sharpen=.6,dmax=.4)),("sharpen .3 x.6",dict(soft=.3,sharpen=.6))):
    for rep in (False,True):
        mm,Y,h,i=flow_soft(m,v,rep,maxstep=60,**k); c=crossing_pairs(mm,Y); A0=m.areas(); A=mm.areas(Y); L0=np.linalg.norm(mm.points[mm.lo]-mm.points[mm.hi],axis=1); L=np.linalg.norm(Y[mm.lo]-Y[mm.hi],axis=1); C={}
        for p in c:
            r=[set(mm.reg[mm.inv==e]) for e in p]; key=tuple(sorted({str(g.name[x]) for x in r[0]|r[1]})); C[key]=C.get(key,0)+1
        print(name,rep,len(c),"edge length km before",np.round(np.percentile(L0[c],[0,50,100])*6371,3) if len(c) else "","after",np.round(np.percentile(L[c],[0,50,100])*6371,4) if len(c) else "",[(k_,n_) for k_,n_ in sorted(C.items(),key=lambda t:-t[1])[:6]],flush=True)
i=np.argsort(v/v.sum()*A0.sum()/A0)[:8]; print([(g.name[j],"%.2g"%((v/v.sum()*A0.sum()/A0)[j])) for j in i])
