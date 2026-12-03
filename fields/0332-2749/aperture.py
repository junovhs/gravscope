from pathlib import Path
import json
import numpy as np
from astropy.wcs import WCS
from astropy.io import fits
import warnings
warnings.filterwarnings('ignore',module='astropy.wcs')
from scipy.signal import fftconvolve

Q=json.loads(Path('geometry.json').read_text())
BANDS=('F090W','F115W','F150W','F200W','F277W','F356W','F444W')
rng=np.random.default_rng(82338)
obs={}
for f,b in Q.items():
 out=[]
 poss={n['id']:n['coordinates'] for n in b['neighbors']}
 xy=[(q,poss[q]) for q in b['ids']] if len(b['ids'])>1 else [(i,poss[i]) for i in poss if next(o['distance_arcsec'] for o in b['neighbors'] if o['id']==i)<3.6]
 xy += [('between',b['ref_coordinates'])]+[(k,poss[k]) for k in poss if k not in b['ids'] and next(o['distance_arcsec'] for o in b['neighbors'] if o['id']==k)<2.5]
 root=Path(f)
 for band in BANDS:
  files=list(root.glob('*'+band+'_drz_sci.fits'))
  if not files:continue
  p=files[0];h=fits.getheader(p);wr=WCS(h).celestial;a=fits.getdata(p).astype(float)
  ww=np.linalg.norm(wr.pixel_scale_matrix[:,0])*3600
  xgal,ygal=wr.world_to_pixel_values(*np.array(list(poss.values())).T)
  for rc in (.18,.25,.34):
   xy0=np.arange(-24,25);R=np.hypot(xy0[:,None],xy0[None,:])*ww
   aperture=R<=rc;annulus=(R>.50)&(R<.72)
   mask=np.isfinite(a)&(a!=0)
   nancount=lambda m: fftconvolve(~mask,m,mode='same')>.01
   bad=nancount(aperture|annulus)
   signal=fftconvolve(np.where(mask,a,0),aperture.astype(float)-annulus*aperture.sum()/annulus.sum(),mode='same')
   X,Y=np.meshgrid(np.arange(a.shape[1]),np.arange(a.shape[0]))
   galmask=np.any(np.hypot(X[None]-xgal[:,None,None],Y[None]-ygal[:,None,None])*ww<.62,axis=0)
   ok=~(bad|galmask)&(X>=25)&(Y>=25)&(X<a.shape[1]-25)&(Y<a.shape[0]-25)
   for name,(ra,dec) in xy:
    px,py=map(float,wr.world_to_pixel_values(ra,dec));ix,iy=round(px),round(py)
    for limit in (1.8,3.4):
     blank_values=signal[ok&(np.hypot(X-px,Y-py)*ww<limit)]
     if not (0<=ix<a.shape[1] and 0<=iy<a.shape[0]) or len(blank_values)<200 or bad[iy,ix]:
      out.append(dict(band=band,id=name,aperture_arcsec=rc,local_radius_arcsec=limit,coverage=False));continue
     m=np.median(blank_values);noise=1.4826*np.median(np.abs(blank_values-m))
     mag=-2.5*np.log10((signal[iy,ix]-m)*1e6*abs(np.linalg.det(wr.pixel_scale_matrix))*(np.pi/180)**2/3631.) if signal[iy,ix]>m else None
     lim=-2.5*np.log10(5*noise*1e6*abs(np.linalg.det(wr.pixel_scale_matrix))*(np.pi/180)**2/3631.)
     out.append(dict(band=band,id=name,coverage=True,aperture_arcsec=rc,local_radius_arcsec=limit,snr=float((signal[iy,ix]-m)/noise),
       corrected_aperture_sum=float(signal[iy,ix]-m),aperture_noise=float(noise),aperture_AB=mag,aperture_5sigma_depth_AB=lim,overlapping_blank_locations=len(blank_values)))
 obs[f]=out
Path('aperture-check.json').write_text(json.dumps(obs,indent=2)+'\n')
for f,v in obs.items():
 print(f)
 for q in v:
  if q['aperture_arcsec']==.25 and q['local_radius_arcsec']==3.4:
   print(q['band'],q['id'],q.get('coverage'),(round(q['snr'],2),round(q['aperture_5sigma_depth_AB'],2),round(q['aperture_AB'],2) if q['aperture_AB'] is not None else None) if q.get('coverage') else None)
