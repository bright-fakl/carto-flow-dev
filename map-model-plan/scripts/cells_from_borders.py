"""density, coverage and owner of every cell from the borders alone, region by region, against the library"""
from flow_common import *; from gridflow import _piece,_circle,_areas; import geopandas as gpd; from shapely.geometry import box
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries as lf
from carto_flow.flow_cartogram.sphere_rings import SphereRings; from carto_flow.geo_utils.plane import to_plane
@njit(cache=True)
def _emit(rr,cc,gg,ww,k,u0,v0,u1,v1,col,g,ny):
    du=u1-u0
    if du==0.: return k
    v0=min(max(v0,0.),float(ny)); v1=min(max(v1,0.),float(ny)); lo,hi=(v0,v1) if v0<=v1 else (v1,v0); r=min(int(lo),ny-1); last=min(int(hi),ny-1); s=du/(hi-lo) if hi>lo else 0.
    while r<=last:
        a=max(lo,float(r)); b=min(hi,r+1.); f=du if r==last and a==lo else s*(b-a); t=.5*(a+b)-r
        for q,z in ((r,f*(1.-t)),(r+1,f*t)):
            rr[k]=q; cc[k]=col; gg[k]=g; ww[k]=z; k+=1
        r+=1
    return k
@njit(cache=True)
def pieces(U,a,b,reg,nx,ny,periodic,cap):
    rr=np.empty(cap,np.int32); cc=np.empty(cap,np.int32); gg=np.empty(cap,np.int32); ww=np.empty(cap); k=0
    for e in range(len(a)):
        u0,v0=U[a[e]]; u1,v1=U[b[e]]
        if periodic: u1=u0+(u1-u0+nx/2)%nx-nx/2
        n=int(np.floor(u0)); step=1 if u1>u0 else -1; ua,va,c=u0,v0,n
        if u1==u0: continue
        while True:
            end=float(c+1 if step>0 else c); done=end>=u1 if step>0 else end<=u1
            ub,vb=(u1,v1) if done else (end,v0+(end-u0)/(u1-u0)*(v1-v0)); k=_emit(rr,cc,gg,ww,k,ua,va,ub,vb,c%nx if periodic else min(max(c,0),nx-1),reg[e],ny)
            if done: break
            ua,va=ub,vb; c+=step
    return rr[:k],cc[:k],gg[:k],ww[:k]
@njit(cache=True)
def scan(o,rr,cc,gg,ww,rho,nx,ny,base,sums):
    R=np.zeros((ny,nx)); C=np.zeros((ny,nx)); B=np.zeros((ny,nx)); M=np.full((ny,nx),-1); i=0; n=len(o)
    while i<n:
        c,g=cc[o[i]],gg[o[i]]; run=base[g]; j=i
        if run>1e-12:
            for y in range(0,rr[o[i]]):
                R[y,c]+=run*rho[g]; C[y,c]+=run
                if run>B[y,c]: B[y,c]=run; M[y,c]=g
        while j<n and cc[o[j]]==c and gg[o[j]]==g:
            r=rr[o[j]]
            while j<n and cc[o[j]]==c and gg[o[j]]==g and rr[o[j]]==r: run+=ww[o[j]]; j+=1
            stop=rr[o[j]] if j<n and cc[o[j]]==c and gg[o[j]]==g else ny
            for y in range(r,min(stop,ny)):
                if run>1e-12:
                    R[y,c]+=run*rho[g]; C[y,c]+=run
                    if run>B[y,c]: B[y,c]=run; M[y,c]=g
        i=j
    return R,C,B,M
def fields(m,U,rho,nx,ny,periodic):
    rr,cc,gg,ww=pieces(U,m.a,m.b,m.reg,nx,ny,periodic,int(40*len(m.a)+8*(np.abs(U[m.a]-U[m.b]).sum()%1e7)))
    ww=-ww if False else ww
    o=np.lexsort((rr,gg,cc)); return scan(o,rr,cc,gg,ww,rho,nx,ny,np.zeros(m.n),None)
def norm(R,C,mean): return R+np.clip(1-C,0,1)*mean
s=load_us_census(population=True)
ov=gpd.GeoDataFrame({"Population":[1.,2.,3.]},geometry=[box(0,0,10,10),box(9,0,20,10),box(20,0,30,10)],crs=3857)
for lab,g,G in (("states",s,256),("overlap",ov,128)):
    m=read(g,False); gr=lib_grid(g,G); v=g.Population.to_numpy(float); A=shapely.area(np.asarray(g.geometry)); mean=v.sum()/A.sum()
    U=np.column_stack([(m.points[:,0]-gr.x_coords[0])/gr.dx+.5,(m.points[:,1]-gr.y_coords[0])/gr.dy+.5])
    for _ in range(2): t=time.perf_counter(); R,C,B,M=fields(m,U,v/A,gr.sx,gr.sy,False); t=time.perf_counter()-t
    # region on the left: sign so that covered cells are positive
    if C.sum()==0: m.a,m.b=m.b,m.a; R,C,B,M=fields(m,U,v/A,gr.sx,gr.sy,False)
    D=norm(R,C,mean); t1=time.perf_counter(); L=lf(g,"Population",gr,mean_density=mean) if False else None
    import inspect
    from carto_flow.flow_cartogram import density as dd
    L=dd._exact_density(list(g.geometry),v,gr,mean,None,True,False); t1=time.perf_counter()-t1; LR=L[0]; LM=L[1]
    print(lab,"density largest difference relative to its largest value %.1e"%(np.abs(D-LR).max()/LR.max()),"owner cells that differ",(np.where(B>=.5,M,-1)!=LM).sum(),"of",LM.size,"time model %.4f library %.4f"%(t,t1),flush=True)

# sphere, edges straight in longitude and latitude as in the library
def grid_xy(P,nx,ny): return np.column_stack([(np.arctan2(P[:,1],P[:,0])+np.pi)*nx/2/np.pi,(np.arcsin(np.clip(P[:,2],-1,1))+np.pi/2)*ny/np.pi])
W=load_world(); m=read(W,True); v=W.pop_est.to_numpy(float); gr=sphere_grid(512); nx,ny=gr.sx,gr.sy; U=grid_xy(m.points,nx,ny)
rings=SphereRings(list(to_plane(W).geometry)); A=rings.compute_areas(); mean=v.sum()/A.sum()
rr,cc,gg,ww=pieces(U,m.a,m.b,m.reg,nx,ny,True,400*len(m.a)); sgn=-1. if ww[gg==int(np.argmax(np.bincount(m.reg)))].size and False else 1.
fin=np.bincount(gg,ww,m.n)/nx; print("winding of regions around the axis",{W.name[i]:round(float(fin[i]),3) for i in np.flatnonzero(np.abs(fin)>.5)})
o=np.lexsort((rr,gg,cc)); R,C,B,M=scan(o,rr,cc,gg,ww,v/A,nx,ny,np.where(fin<-.5,1.,0.),None); D=norm(R,C,mean); LR,LM=rings.density(v,mean,gr)
i=np.unravel_index(np.argmax(np.abs(D-LR)),D.shape); print("world density: largest difference relative %.1e, 99.9th percentile %.1e"%(np.abs(D-LR).max()/LR.max(),np.percentile(np.abs(D-LR),99.9)/LR.max()),"owner cells differ",(np.where(B>=.5,M,-1)!=LM).sum(),"of",LM.size)

# the same after a flow with folded regions, and with timing
gr=sphere_grid(256); nx,ny=gr.sx,gr.sy; mm,X,i=flow(m,v,gr,options=MorphOptions(show_progress=False))
U=grid_xy(X,nx,ny); a=mm.areas(X)*RE**2; rho=np.where(a>0,v/np.where(a>0,a,1),0.)
for _ in range(2): t=time.perf_counter(); rr,cc,gg,ww=pieces(U,m.a,m.b,m.reg,nx,ny,True,400*len(m.a)); fin=np.bincount(gg,ww,m.n)/nx; o=np.lexsort((rr,gg,cc)); R,C,B,M=scan(o,rr,cc,gg,ww,rho,nx,ny,np.where(fin<-.5,1.,0.),None); t=time.perf_counter()-t
r2=SphereRings(list(to_plane(W).geometry)); t1=time.perf_counter(); r2.density(v,mean,gr); t1=time.perf_counter()-t1
print("after the flow: cells with coverage below -0.001: %d, above 1.001: %d; time model %.4f library %.4f"%((C<-1e-3).sum(),(C>1.001).sum(),t,t1))
