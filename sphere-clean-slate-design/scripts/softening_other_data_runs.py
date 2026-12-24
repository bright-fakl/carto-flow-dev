from softening_runs import *
from library_reference import lib
import contextlib, io
# other inputs: do the settings that worked hold up?
D=data(); 
def case(lab,g,val,sph,ths):
    m=read(g,sph); v=g[val].to_numpy(float); print(lab,"input crossings",summary(m,m.points)[0],"library:",flush=True)
    lib(lab,g,val,sph,512 if sph else 256,rep=1)
    for th in ths:
        for n,k in (("plain",{}),("sharpen 1 x.8 step 1",dict(soft=1.,sharpen=.8)),("sharpen 1 x.6 step .4",dict(soft=1.,sharpen=.6,dmax=.4))):
            for rep in (False,True): go(lab,n+" theta %g"%th,m,v,rep,maxstep=60,theta=th,**k)
for lab in ("states coarse","world coarse"): g,val,sph=D[lab]; case(lab,g,val,sph,(.2,)if not sph else (1e-6,))
g=D["world"][0].copy(); g=g[g.gdp_md_est>0] if "gdp_md_est" in g else g; print(list(g.columns)); c="gdp_md_est" if "gdp_md_est" in g else "gdp_md"
if c in g: case("world gdp",g.reset_index(drop=True),c,True,(1e-6,))
for sd in range(3):
    rng=np.random.default_rng(sd)
    for lab,ths in (("states",(.2,)),("world",(1e-6,))):
        g,_,sph=D[lab]; g=g.copy(); A=read(g,sph).areas(); g["r"]=A*np.exp(rng.normal(size=len(g))); case(lab+" random %d"%sd,g,"r",sph,ths)
