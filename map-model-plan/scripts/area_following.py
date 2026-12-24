from folded_regions import *
W=load_world(); w=W[(W.pop_est>0)&(W.continent!="Seven seas (open ocean)")&(W.gdp_md_est>0)].reset_index(drop=True)
m=follow(read(w,True)); f=m.areas; H=[]
def g(P=None): a=f(P); H.append(a/(4*np.pi)); return a
m.areas=g; mm,X,i=flow(m,w.gdp_md_est.to_numpy(float),sphere_grid(64),options=MorphOptions(show_progress=False,stall_patience=None,n_iter=5000))
H=np.array(H); bad=np.flatnonzero((H.min(0)<-.02)|(H.max(0)>.9)); print("calls",len(H),"best iterate",i["n"])
for r in bad: 
    j=np.argmax(np.abs(np.diff(H[:,r]))); print(w.name[r],"input %.5f first below 0 at %d, min %.2f max %.2f, largest one-step change %.3f at %d"%(H[0,r],np.argmax(H[:,r]<0),H[:,r].min(),H[:,r].max(),np.abs(np.diff(H[:,r])).max(),j))
