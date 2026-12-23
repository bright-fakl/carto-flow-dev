from modulators import *
s=load_us_census(population=True); m=read(s,False); v=s.Population.to_numpy(float); km=np.ptp(m.points)/1e3; P=lambda e:(2**e-1)*100
for n,k in {"tensor 30 deg 2/0.5":dict(mod=tensor(np.pi/6,2.,.5)),"multiplicative 0.6..1.4":dict(mod=mult),"Dx=2 Dy=0.5":dict(D=(2.,.5)),"smooth 25 km":dict(soft=25e3/np.sqrt(m.areas().mean())),"normal decay 100 km, floor 0.2":dict(mod=normal_decay(100/km,.2))}.items():
    for gain in (False,True):
        t=time.time(); Y,h=flowmod(m,v,gain=gain,maxstep=20,**k); print(n,"gain" if gain else "plain loop","%.1fs"%(time.time()-t),"steps",len(h)-1,"mean/max %.2f/%.1f"%tuple(P(h[-1])),"crossings",valid(m,Y),"width %.0f km"%(np.ptp(Y[:,0])/1e3),flush=True)
