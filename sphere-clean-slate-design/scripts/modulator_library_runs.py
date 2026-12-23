import warnings; warnings.filterwarnings("ignore")
import time, numpy as np
from model import *; from crossings import valid
from carto_flow.data import *
from carto_flow import create_flow_cartogram, MorphOptions
from carto_flow.flow_cartogram import *
from carto_flow.flow_cartogram.anisotropy import *
from carto_flow.flow_cartogram.density import DensityBorderExtension
s=load_us_census(population=True)
class M(VelocityModulator):
    def __call__(self,vx,vy,grid,mask): f=np.linspace(.6,1.4,vx.shape[1])[None]; return vx*f,vy*f
for n,k in {"none":{}, "decay 100":dict(anisotropy=BoundaryDecay(1e5,.2)),"decay 300 floor 0":dict(anisotropy=BoundaryDecay(3e5,0.)),"normal 100":dict(anisotropy=BoundaryNormalDecay(1e5,.2)),"tensor":dict(anisotropy=DirectionalTensor(theta=np.pi/6,Dpar=2.,Dperp=.5)),"mult":dict(anisotropy=M()),"Dx2 Dy.5":dict(Dx=2.,Dy=.5),"vsmooth 25km":dict(anisotropy=Smooth(25e3)),"density ext 200":dict(density_mod=DensityBorderExtension(1e5,2e5))}.items():
    t=time.time(); r=create_flow_cartogram(s,"Population",options=MorphOptions(show_progress=False,**k)); t=time.time()-t; g=r.to_geodataframe(); m=read(g,False); e=r.get_errors(); b=g.total_bounds
    print("library",n,"%.1fs"%t,r.status,"mean/max %.2f/%.1f"%(e.mean_error_pct,e.max_error_pct),"crossings",valid(m,m.points),"width %.0f km"%((b[2]-b[0])/1e3),flush=True)
