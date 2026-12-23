"""Many random shapes and turns: coverage on the grid against the exact area, and the solver input against the closed outlines of the library."""
from flow_runs import *; from turning import *; import geopandas as gpd
G=sphere_grid(256); S_=Surface(True,G,MorphOptions()); cell=np.diff(np.sin(np.linspace(-np.pi/2,np.pi/2,G.sy+1)))[:,None]*2*np.pi/G.sx
rng=np.random.default_rng(0); W=load_world(); m=read(W,True); J=m.jump_matrix(); m.jump=lambda d:J@d; out=[]

for k in range(200):
    Q=Ro.random(random_state=k); P=Q.apply(m.points)
    if k%4==1: P=to_pole(P[rng.integers(len(P))]).apply(P); P[np.argmax(P[:,2])]=[0,0,1.]          # a border point on the pole
    if k%4==2: e=rng.integers(m.ne); c=P[m.lo[e]]+P[m.hi[e]]; P=to_pole(c/np.linalg.norm(c)).apply(P)   # the pole on a border
    if k%4==3: P=to_pole(P[rng.integers(len(P))]).apply(P); P=P*[1,-1,-1]; P[np.argmin(P[:,2])]=[0,0,-1.]   # a border point on the south pole
    A=m.areas(P); r=S_.density(m,P,np.ones(m.n),0.); r=r-np.round(np.median(r)) if False else r; f=(r*cell).sum(); full=np.round((A.sum()-f)/(4*np.pi)); out.append((k%4,(f+full*4*np.pi)/A.sum()-1, r.min()+full, r.max()+full))
o=np.array(out); [print(q,o[o[:,0]==q][:,1:].min(0),o[o[:,0]==q][:,1:].max(0)) for q in range(4)]; print("200 turned worlds: covered area on the grid against the exact land area: worst %.1e; coverage range %.3f to %.3f"%(np.abs(o[:,1]).max(),o[:,2].min(),o[:,3].max()))
