from repair_runs import *
def pre_lib(m,v):
    """as in the library: landmasses are groups of regions that touch, all parts of a region stay together; shrink only"""
    from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components
    u=np.unique(np.column_stack([m.a,m.reg]),axis=0); B=csr_matrix((np.ones(len(u)),(u[:,1],u[:,0])),(m.n,len(m.points))); nc,l=connected_components(B@B.T,False); A=m.areas(); T=v/v.sum()*A.sum(); f=np.minimum(np.sqrt(np.bincount(l,T,nc)/np.bincount(l,A,nc)),1.); P=m.points.copy()
    pl=np.full(len(P),-1); pl[m.a]=l[m.reg]
    for c in range(nc): i=pl==c; z=P[i].mean(0); P[i]=z+f[c]*(P[i]-z)
    return Map(False,P,m.a,m.b,m.reg,m.n)
def dense(m,h):
    P0=m.points.copy()
    while True:
        L=np.linalg.norm(P0[m.lo]-P0[m.hi],axis=1); e=np.flatnonzero(L>h)
        if not len(e): return m
        m,P0=grow(m,e,P0)
if __name__=="__main__":
    D=data()
    def go(lab,q,v,a,rep,**k):
        t=time.perf_counter(); mm,Y,h,i=flow_repair(q,v,rep,total=a,**k); t=time.perf_counter()-t; print(" ",lab,"repair" if rep else "check",k,"%.2fs (repair %.2f)"%(t,i["repair_s"]),"steps",len(h)-1,"mean/max %.2f/%.1f"%tuple(P_(h[-1])),"added",i["added"],"crossings %d regions %d overlap %.5f%%"%summary(mm,Y),flush=True)
    if sys.argv[1]=="w":
        for lab in ("states","states coarse"):
            g,val,_=D[lab]; m=read(g,False); v=g[val].to_numpy(float); q=pre_lib(m,v)
            for rep in (False,True): go(lab+" prescale by region groups",q,v,m.areas().sum(),rep)
        for lab in ("world","world coarse"):
            g,val,_=D[lab]; m0=read(g,True); v=g[val].to_numpy(float); a=m0.areas().sum(); m=dense(m0,.005); print(lab,"points",len(m0.points),"->",len(m.points))
            for rep in (False,True): go(lab+" dense",m,v,a,rep); go(lab+" dense prescale",prescale(m,v,False),v,a,rep)
    else:
        g=load_us_census(population=True,level="county"); m=read(g,False); v=g["Population"].to_numpy(float)
        for rep in (False,True): go("counties",m,v,m.areas().sum(),rep)
