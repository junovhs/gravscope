"""Train a compact source's intrinsic observed covariance on A only.

Condition on both catalog positions and F277W ratio for the SIE family. Hold
out B core pixels in the other five filters. Known centroids only: no blind
astrometric prediction. Report predictive shape both with and without an
amplitude nuisance, against an independent unresolved source null.
"""
import json,warnings
from pathlib import Path
import numpy as np
from scipy.ndimage import shift
from scipy.optimize import minimize
from scipy.signal import fftconvolve
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from lenstronomy.LensModel.Profiles.sie import SIE
warnings.filterwarnings('ignore')
fld=Path('field')
out=Path('run')
G=json.loads((out/'ratio-models.json').read_text())
C=np.array([q[1:] for q in G['coordinates']])
host=SkyCoord(*C[0],unit='deg')
targets=SkyCoord(C[1:,0],C[1:,1],unit='deg')
ox,oy=[q.arcsec for q in host.spherical_offsets_to(targets)]
L=SIE(NIE=False)
h=12
Y,X=np.mgrid[-h:h+1,-h:h+1];P=np.stack([X,Y],axis=-1)
Yk,Xk=np.mgrid[-12:13,-12:13];Pk=np.stack([Xk,Yk],axis=-1)
models=[]
for tag in ('wide_mass_PA','within20_of_light_PA'):
 for m in G[tag]['roots_modeled']:
  e,pa=m['e'],np.radians(m['mass_pa_deg'])
  e1,e2=e*np.cos(2*pa),e*np.sin(2*pa)
  g1=m['shear'] # actual components recovered by nearest model roots? supplied below
  if 'shear_components' not in m: raise ValueError('regenerate ratio model receipt with shear components')
  g1,g2=m['shear_components']; b=m['theta_E']; x0,y0=m['center']
  def mapq(x,y):
   return np.array([x-g1*x-g2*y,y-g2*x+g1*y])-np.array(L.derivatives(x,y,b,e1,e2,x0,y0))
  J=[]
  eps=.001
  for i in range(2):
   x,y=ox[i],oy[i]
   J.append(np.column_stack(((mapq(x+eps,y)-mapq(x-eps,y))/(2*eps),
                           (mapq(x,y+eps)-mapq(x,y-eps))/(2*eps))))
  models.append((tag,np.asarray(J),m))

def model(psf,cov,center):
 if cov is None:
  s=psf
 else:
  eig=np.linalg.eigvalsh(cov)
  if eig[0]<.01:cov=cov+np.eye(2)*(.01-eig[0])
  arg=np.einsum('...i,ij,...j->...',Pk,np.linalg.inv(cov),Pk)
  k=np.exp(-.5*arg);k/=k.sum()
  s=fftconvolve(psf,k,mode='same')
 s=shift(s,np.array(center)[::-1],order=3,mode='constant',prefilter=True)
 return s[24-h:24+h+1,24-h:24+h+1]
def fit(d,rms,cen):
 z=np.hypot(X-cen[0],Y-cen[1])
 valid=np.isfinite(d)&np.isfinite(rms)&(rms>0)
 ann=valid&(z>=7)&(z<=11.5);core=valid&(z<=6)
 R=np.stack([np.ones_like(X),X/h,Y/h,(X/h)**2,X*Y/h**2,(Y/h)**2],axis=-1)
 coeff=np.linalg.lstsq(R[ann]/rms[ann,None],d[ann]/rms[ann],rcond=1e-7)[0]
 v=d-R@coeff
 return v,core,np.median(rms[core]),coeff
D={}; arrays={}
for b in ['F090W','F115W','F150W','F356W','F444W']:
 f=next(fld.glob('*'+b+'_drz_sci.fits'));w=f.with_name(f.name.replace('_sci.','_rms.'))
 hh=fits.open(f,memmap=True);ww=fits.open(w,memmap=True)
 wcs=WCS(hh[0].header).celestial
 xy=np.array(wcs.world_to_pixel(targets)).T
 centers=np.round(xy).astype(int); frac=xy-centers
 pixjac=[]
 bundle=[]
 for j,(u,v) in enumerate(centers):
  p=wcs.pixel_to_world([xy[j,0]+1,xy[j,0]],[xy[j,1],xy[j,1]+1])
  pixjac.append(np.array([q.arcsec for q in targets[j].spherical_offsets_to(p)]))
  cut=np.array(hh[0].data[v-h:v+h+1,u-h:u+h+1],float)
  rms=np.array(ww[0].data[v-h:v+h+1,u-h:u+h+1],float)
  rec=fit(cut,rms,frac[j]);bundle.append(rec)
  arrays[f'{b}_{j}_science']=cut;arrays[f'{b}_{j}_rms']=rms;arrays[f'{b}_{j}_background_subtracted']=rec[0];arrays[f'{b}_{j}_heldout_core_mask']=rec[1]
 bysplit={}
 for s in ('','_split0','_split1'):
  K=fits.getdata(Path('psf')/(b+'_psf'+s+'.fits')).astype(float);K/=K.sum()
  da,ma,sa,_=bundle[0]; db,mb,sb,_=bundle[1]
  def measure(d,mask,noise,p,auto=True,amp=None):
   if auto:amp=float((d[mask]@p[mask])/(p[mask]@p[mask]))
   return float(np.sum(((d[mask]-amp*p[mask])/noise)**2)),float(amp)
  def cov(q):
   T=np.array([[q[0],0],[q[2],q[1]]]);return T@T.T
  def fitA(q):
   p=model(K,cov(q),frac[0]+q[3:])
   return measure(da,ma,sa,p)[0]
  initial=minimize(fitA,[.35,.35,0,0,0],method='Powell',bounds=[(.08,3),(.08,3),(-2,2),(-.75,.75),(-.75,.75)],
    options={'maxiter':45,'xtol':.002})
  qa=initial.x
  A=model(K,cov(qa),frac[0]+qa[3:]); ampA=measure(da,ma,sa,A)[1]
  a_point=minimize(lambda d:measure(da,ma,sa,model(K,None,frac[0]+d))[0], [0,0],method='Powell',bounds=[(-.75,.75)]*2)
  pnull=model(K,None,frac[1])
  pointB,ampB=measure(db,mb,sb,pnull)
  independentB=minimize(lambda d:measure(db,mb,sb,model(K,None,frac[1]+d))[0], [0,0],method='Powell',bounds=[(-.75,.75)]*2)
  rows=[]
  predictions=[]
  for tag,J,m in models:
   M=np.linalg.solve(J[1]@pixjac[1],J[0]@pixjac[0])
   predicted=M@cov(qa)@M.T
   # Treat independently cataloged B centroid as fixed in the comparison.
   p=model(K,predicted,frac[1]+np.clip(M@qa[3:],-.75,.75))
   amp=ampA*m['ratio']
   fixed,_=measure(db,mb,sb,p,False,amp)
   shape,local=measure(db,mb,sb,p)
   rows.append(dict(family=tag,ratio=float(m['ratio']),objective_fixed=fixed,objective_shape_only=shape,fitted_amplitude=local,
     objective_null_same_fixed_amp=measure(db,mb,sb,pnull,False,amp)[0],predicted_cov=predicted.tolist()))
   predictions.append(amp*p)
  bysplit[s or 'median']=dict(a_point_objective=float(a_point.fun),a_fit_objective=float(initial.fun),a_cov=cov(qa).tolist(),
    fitted_amp_A=ampA,null_B_fixed_centroid_objective=pointB,null_B_free_centroid_objective=float(independentB.fun),null_B_flux=ampB,n_B_pixels=int(mb.sum()),B_noise=sb,models=rows)
  if not s:
   arrays[f'{b}_A_training_model']=A*ampA
   arrays[f'{b}_B_point_null_model']=pnull*ampB
   arrays[f'{b}_B_lens_models']=np.asarray(predictions)
 D[b]=bysplit
(out/'holdout-shape.json').write_text(json.dumps(D,indent=2,allow_nan=False)+'\n')
np.savez_compressed(out/'holdout-model-arrays.npz',**arrays)
for b,dd in D.items():
 for s,d in dd.items():
  r=d['models']; dlt=[q['objective_shape_only']-d['null_B_fixed_centroid_objective'] for q in r]
  print(b,s,'A ext improvement',round(d['a_point_objective']-d['a_fit_objective'],2),'B morphology relative to point null min median max',*[round(v,3) for v in (np.min(dlt),np.median(dlt),np.max(dlt))],
        'B size-independent point residual',round(d['null_B_free_centroid_objective'],2),flush=True)
