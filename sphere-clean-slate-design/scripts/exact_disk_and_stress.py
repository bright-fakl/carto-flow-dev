import warnings; warnings.filterwarnings("ignore")
import time, numpy as np
from landmass import *; from crossings import valid
from carto_flow.data import *
# exact disk test of the grid study: a dense circular region, velocity at its outline
def cap(center,ang,n=720):
    c=center/np.linalg.norm(center); e=np.cross(c,[.3,.5,.81]); e/=np.linalg.norm(e); f=np.cross(c,e); t=np.arange(n)*TAU/n
    return np.cos(ang)*c+np.sin(ang)*(np.cos(t)[:,None]*e+np.sin(t)[:,None]*f)
rng=np.random.default_rng(0)
for deg in (3,10,30,110,150):
    for lab,cs in (("0.5 deg from pole",[np.array([np.sin(np.radians(.5)),0,np.cos(np.radians(.5))])]),("8 random",list(rng.normal(size=(8,3))))):
        er=[]
        for c in cs:
            P=cap(c,np.radians(deg)); k=len(P); a=np.arange(k); b=np.roll(a,-1); m=Map(True,P,a,b,np.zeros(k,int),1); w=np.where(a<b,1.,1.); V=direct(P,P[a],P[b],w,True)
            # divergence 1 inside against -A/(4pi - A) outside after the neutral background: speed at the outline = A_cap (1 - A_cap/4pi) / (2 pi sin)
            A=TAU*(1-np.cos(np.radians(deg))); ex=A*(1-A/(4*np.pi))/(TAU*np.sin(np.radians(deg))); out=(P*np.cos(np.radians(deg))-c/np.linalg.norm(c)); out/=np.linalg.norm(out,axis=1)[:,None]
            er.append(np.linalg.norm(V-ex*out,axis=1).mean()/ex)
        print("cap %d deg, %s: mean velocity error at the outline %.1e"%(deg,lab,max(er)))
W=load_world(); m=read(W,True); n=len(W); nc,l=pieces(m)
ws={"gdp":W.gdp_md_est.to_numpy(float),"equal":np.ones(n)}
for s in range(6): ws["lognormal sigma 2 seed %d"%s]=np.random.default_rng(s).lognormal(0,2,n)
for k,v in ws.items():
    T=v/v.sum()*m.areas().sum()/m.areas(); t=time.time(); Y,h,_=flow2(m,v,near=.15,maxstep=60); t=time.time()-t; c=valid(m,Y); x=sum(l[m.lo[i]]!=l[m.lo[j]] for i,j in valid.bad)
    print(k,"growth max %.0f shrink max 1/%.0f"%(T.max(),1/T.min()),"steps",len(h)-1,"%.1fs"%t,"mean/max err %",(h[-1]*100).round(3),"crossings",c,"between landmasses",x,flush=True)
