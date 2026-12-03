"""Conditional geometry and one-band flux test on 0055–3749 reserve.

The other five bands' values are reported separately. This is not measurements of
mass or magnification; host light angles are measured to define a sensitivity run.
"""
import glob,json,warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from scipy.optimize import root
from lenstronomy.LensModel.Profiles.sie import SIE
warnings.filterwarnings('ignore')
folder=Path('field')
cat=fits.getdata(next(folder.glob('*master.fits')),1)
ids=[33254,29459,28962]
take=[np.flatnonzero(cat['id']==i)[0] for i in ids]
rr=cat[take]
host=SkyCoord(float(rr['ra'][0]),float(rr['dec'][0]),unit='deg')
sky=SkyCoord(rr['ra'][1:].astype(float),rr['dec'][1:].astype(float),unit='deg')
x,y=map(lambda v:v.arcsec,host.spherical_offsets_to(sky))
light={}
n=35
for band in ['F150W','F277W','F356W']:
 f=next(folder.glob('*'+band+'_drz_sci.fits'))
 a,h=fits.getdata(f,header=True,memmap=True);w=WCS(h).celestial
 j,k=w.world_to_pixel(host);i,l=round(float(j)),round(float(k))
 cut=np.array(a[l-n:l+n+1,i-n:i+n+1],float)
 gx,gy=np.meshgrid(np.arange(i-n,i+n+1),np.arange(l-n,l+n+1))
 q=host.spherical_offsets_to(w.pixel_to_world(gx,gy))
 u,v=q[0].arcsec,q[1].arcsec;rad=np.hypot(u,v)
 result=[]
 for lo,hi in [(0,.32),(.16,.54),(.32,.8)]:
  mask=(rad>=lo)&(rad<hi)&np.isfinite(cut)
  z=np.maximum(cut[mask]-np.median(cut[(rad>.92)&(rad<1.04)]),0)
  xy=np.array([u[mask],v[mask]])
  cen=(xy*z).sum(axis=1)/z.sum(); uv=xy-cen[:,None]
  Q=(uv*z)@uv.T/z.sum()
  val,vec=np.linalg.eigh(Q); k0=vec[:,-1]
  result.append(dict(lo=lo,hi=hi,pa_from_east_deg=float(np.degrees(np.arctan2(*k0[::-1]))%180),circular_aperture_moment_q=float(np.sqrt(val[0]/val[1]))))
 light[band]=result
L=SIE(NIE=False)
N=60000
def run(prior):
 r=np.random.default_rng(70733254)
 tx,ty=r.normal(0,.033,(2,N)).clip(-.08,.08)
 e=r.uniform(0,.35,N)
 ep=r.uniform(0,np.pi,N)
 g=r.uniform(0,.14,N);gp=r.uniform(0,np.pi,N)
 if prior:
  pa=np.radians(light['F277W'][1]['pa_from_east_deg'])
  ep=pa+r.uniform(-np.pi/9,np.pi/9,N)
  e=r.uniform(.08,.35,N)
 e1,e2=e*np.cos(2*ep),e*np.sin(2*ep)
 g1,g2=g*np.cos(2*gp),g*np.sin(2*gp)
 def unit(u,v):
  return np.asarray(L.derivatives(u,v,1.,e1,e2,tx,ty))
 dx=x[0]-x[1];dy=y[0]-y[1]
 P=unit(x[0],y[0])-unit(x[1],y[1])
 V=np.array([dx-(g1*dx+g2*dy),dy-(g2*dx-g1*dy)])
 b=(P*V).sum(0)/(P*P).sum(0)
 diff=np.linalg.norm(V-b*P,axis=0)
 withpos=(diff<.035)&(b>=.15)&(b<=3.2)
 def map_xy(px,py,ii):
  return np.array([px-g1[ii]*px-g2[ii]*py,py-g2[ii]*px+g1[ii]*py])-np.array(L.derivatives(px,py,b[ii],e1[ii],e2[ii],tx[ii],ty[ii]))
 def det(px,py,ii):
  h=.001
  A=(map_xy(px+h,py,ii)-map_xy(px-h,py,ii))/(2*h)
  B=(map_xy(px,py+h,ii)-map_xy(px,py-h,ii))/(2*h)
  return A[0]*B[1]-A[1]*B[0]
 inds=np.flatnonzero(withpos)
 dA=det(x[0],y[0],inds);dB=det(x[1],y[1],inds)
 ratio=np.abs(dA/dB)
 par=dA*dB<0
 # Fixed broad ±0.04 tolerance around observed F277W ratio; don't tune to other bands.
 good=par&(abs(ratio-.27532318766173025)<=.04)
 runs=[]
 coords=np.array([x,y]).T
 for i in inds[good][np.argsort(diff[inds[good]])[:24]]:
   source=(map_xy(x[0],y[0],i)+map_xy(x[1],y[1],i))/2
   roots=[]
   for a in np.linspace(0,2*np.pi,36,endpoint=False):
    for rr in (.15,.42,.8,1.2,1.75):
     p=root(lambda pt:map_xy(*pt,i)-source,rr*b[i]*np.array([np.cos(a),np.sin(a)]))
     if not np.all(np.isfinite(p.x)) or np.linalg.norm(map_xy(*p.x,i)-source)>5e-4:continue
     if any(np.linalg.norm(p.x-z['xy'])<.012 for z in roots):continue
     if np.linalg.norm(p.x)>5:continue
     da=float(det(x[0],y[0],i));dr=float(det(*p.x,i))
     if dr==0:continue
     roots.append(dict(xy=p.x.tolist(),ratio_to_A=abs(da/dr),nearest=float(np.linalg.norm(coords-p.x,axis=1).min())))
   runs.append(dict(ratio=float(abs(det(x[0],y[0],i)/det(x[1],y[1],i))),theta_E=float(b[i]),e=float(e[i]),mass_pa_deg=float(np.degrees(ep[i])%180),shear=float(g[i]),shear_components=[float(g1[i]),float(g2[i])],center=[float(tx[i]),float(ty[i])],miss=float(diff[i]),roots=roots))
 return dict(draws=N,n_close_astrometry=int(withpos.sum()),n_opposite_parity=int(par.sum()),n_repeat_ratio=int(good.sum()),roots_modeled=runs)
d={'coordinates':[(int(q['id']),float(q['ra']),float(q['dec'])) for q in rr], 'light_moments':light,
   'wide_mass_PA':run(False),'within20_of_light_PA':run(True)}
def serial(o):
 if isinstance(o,np.generic):return o.item()
 raise TypeError(o)
Path('run/ratio-models.json').write_text(json.dumps(d,default=serial,indent=2,allow_nan=False)+'\n')
for key in ['wide_mass_PA','within20_of_light_PA']:
 u=d[key];print(key,{k:v for k,v in u.items() if k!='roots_modeled'},'recovered root counts',[len(x['roots']) for x in u['roots_modeled']])
print('light',light)
