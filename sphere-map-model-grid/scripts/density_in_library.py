"""One step inside today's code: the density of the sphere method from the borders, without closed outlines. Also: today's save, load and next step."""
from flow_runs import *; import carto_flow.flow_cartogram.sphere_rings as SR; import geopandas as gpd, tempfile, os
W=load_world(); w=W[~W.name.isin(["Antarctica","Fr. S. Antarctic Lands"])].reset_index(drop=True)
old=SR.SphereRings.density
def new(self,values,mean_density,grid):
    A=self.compute_areas(); rho=np.where(A>0,np.asarray(values,float)/np.where(A>0,A,1),0.); n=len(self._coords)
    if not hasattr(self,"_nxt"): self._nxt=np.arange(1,n+1); self._nxt[self.ring_off[1:]-1]=self.ring_off[:-1]; self._reg=np.repeat(self.ring_geom,np.diff(self.ring_off)); self._i=np.arange(n)
    r=raster(SR._unit(self._coords),self._i,self._nxt,(rho-mean_density)[self._reg],grid.sx,grid.sy,0.,0.,2*np.pi/grid.sx,np.pi/grid.sy,True,mean_density,True); return r,None
for lab,g in (("world-2",w),("world",W)):
    for G in (256,512):
        for name,f in (("today",old),("density from borders",new)):
            SR.SphereRings.density=f; o=MorphOptions(show_progress=False,grid=G,benchmark=True)
            for _ in range(2): t=time.perf_counter(); r=create_flow_cartogram(g,"pop_est",projection="sphere",options=o); t=time.perf_counter()-t
            e=r.get_errors(); print(lab,G,name,"%.2fs"%t,r.status,"mean/max %.2f/%.0f"%(e.mean_error_pct,e.max_error_pct),str(getattr(r,"timings",getattr(r,"benchmark","")))[:300].replace("\n"," "),flush=True)
SR.SphereRings.density=old
r=create_flow_cartogram(w,"pop_est",projection="sphere",options=MorphOptions(show_progress=False)); f="tmp_x.json"
from carto_flow.flow_cartogram.serialization import load_cartogram
t=time.perf_counter(); r.save(f); t1=time.perf_counter(); q=load_cartogram(f); t2=time.perf_counter(); print("today save %.2f load %.2f s, %.0f kB, bit-equal:"%(t1-t,t2-t1,os.path.getsize(f)/1e3),all(np.array_equal(shapely.get_coordinates(a),shapely.get_coordinates(b)) for a,b in zip(r.snapshots.last().geometry,q.snapshots.last().geometry))); os.remove(f)
y=r.to_geodataframe(); r2=create_flow_cartogram(y.assign(pop_est=w.pop_est.values),"pop_est",projection="sphere",options=MorphOptions(show_progress=False)); n=lambda z:shapely.get_num_coordinates(np.asarray(z)).sum(); print("today: points input %d, state %d, output %d, second step state %d, output %d"%(n(w.geometry),n(r.snapshots.last().geometry),n(y.geometry),n(r2.snapshots.last().geometry),n(r2.to_geodataframe().geometry)))
