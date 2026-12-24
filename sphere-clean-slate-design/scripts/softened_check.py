"""Is the softened edge integral right? Against integration of its definition, for a round region, in the plane and on the sphere."""
import numpy as np; from softened_field import *; from model import near
from scipy.integrate import quad
rng=np.random.default_rng(0); w=0
for _ in range(400):   # one edge: closed form against numerical integration
    a,b,x=rng.normal(size=(3,3)); L=10**rng.uniform(-3,0); b=a+L*b; x=a+(b-a)*rng.uniform()+10**rng.uniform(-4,0)*x; e=10**rng.uniform(-4,-.5); M=(a+b)/2; d=x-M; E=b-a
    v=near(*d,*E,E@E,d@d+e*e); t0=np.clip((x-a)@E/(E@E),0,1); f=lambda t:.5*np.log(((x-a-t*E)**2).sum()+e*e); q=quad(f,0,t0,epsabs=1e-12,epsrel=1e-12,limit=300)[0]+quad(f,t0,1,epsabs=1e-12,epsrel=1e-12,limit=300)[0]; w=max(w,abs(v-q))
print("one edge, closed form against integration: worst difference %.1e"%w)
def edge_sum(P,X,eps,sph):
    n=len(P); i=np.arange(n); o,lo,hi,left=build(.5*(P+np.roll(P,-1,0)),16); ea,eb=i[o],((i+1)%n)[o]; W=np.ones(n); C,r,Q=moments2(P,ea,eb,W,lo,hi,left,3); return field_s(X,np.arange(len(X)),np.arange(len(X))+1,P,ea,eb,W,lo,hi,left,C,r,Q,1e-9,sph,np.full(n,eps**2))[0]
n=4000; t=np.arange(n)*TAU/n
gl,gw=np.polynomial.legendre.leggauss(400)
for sph in (False,True):
    a=.4; P=np.column_stack([a*np.cos(t),a*np.sin(t),0*t]) if not sph else np.column_stack([np.sin(a)*np.cos(t),np.sin(a)*np.sin(t),0*t+np.cos(a)])
    for eps in (0.,.02,.1):
        R=np.array([.1,.3,.39,.41,.6]); X=np.column_stack([R,0*R,0*R]) if not sph else np.column_stack([np.sin(R),0*R,np.cos(R)]); V=edge_sum(P,X,eps,sph); u=V[:,0] if not sph else V[:,0]*np.cos(R)-V[:,2]*np.sin(R); ref=[]
        for q in R:
            if eps==0: ref.append(q/2 if q<a else a*a/2/q) if not sph else ref.append(np.tan(q/2)*(1+np.cos(a))/2 if q<a else (1-np.cos(a))/2/np.tan(q/2)); continue
            # area integral of (x-y)/(r^2+eps^2)/2pi in rings around the center, many angles (smooth and periodic)
            m=4000; ph=(np.arange(m)+.5)*TAU/m; s=0.
            for lo_,hi_ in ((0,min(q,a)),(min(q,a),a)):
                if hi_<=lo_: continue
                y=(lo_+hi_)/2+gl*(hi_-lo_)/2; ww=gw*(hi_-lo_)/2; yy,pp=np.meshgrid(y,ph,indexing="ij")
                if not sph: dx=q-yy*np.cos(pp); g=dx/(dx**2+(yy*np.sin(pp))**2+eps**2)*yy
                else:
                    c=np.cos(q)*np.cos(yy)+np.sin(q)*np.sin(yy)*np.cos(pp); dc=-np.sin(q)*np.cos(yy)+np.cos(q)*np.sin(yy)*np.cos(pp); g=-dc/(2-2*c+eps**2)*np.sin(yy)
                s+=(ww[:,None]*g).sum()*TAU/m/TAU
            ref.append(s)
        ref=np.array(ref); print("sphere" if sph else "plane","softening %.2f"%eps,"outward speed",np.round(u,5),"reference",np.round(ref,5),"worst relative difference %.1e"%np.abs(u/ref-1).max())
