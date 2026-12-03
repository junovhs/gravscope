"""Quality and color checks, not a physical inference for 2325-1203/1061."""
import json
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy.cosmology import FlatLambdaCDM
import numpy as np
from highz_pair_test import flux,test_geometry
P=Path('.');C=fits.getdata(next(P.glob('*master.fits')))
I={int(a):i for i,a in enumerate(C['id'])}
W=WCS(fits.getheader(next(P.glob('*F150W_drz_sci.fits')))).celestial
trips=[(1061,1021,1083),(1376,1776,1719),(1376,1776,1693),(1504,1494,1533),(1704,1706,1758),(9510,9563,9672),(11716,10516,11766)]
results={}
for ctr,a,b in trips:
 ids=[a,b,ctr]; tab=C[[I[i] for i in ids]]
 r,d=W.pixel_to_world_values(tab['x'].astype(float),tab['y'].astype(float))
 p=SkyCoord(r,d,unit='deg'); x,y=p[2].spherical_offsets_to(p[:2]); rad=p[2].separation(p[:2]).arcsec
 geom=test_geometry(r,d)
 cat_ratios={}
 for band in ['F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W']:
  ab=tab['f_JWST_NIRCAM_MULTIPLE_'+band][:2].astype(float)
  err=tab['e_JWST_NIRCAM_MULTIPLE_'+band][:2].astype(float)
  if ab[0]>0 and ab[1]>0:
   ratio=ab[1]/ab[0];cat_ratios[band]=[ratio,ratio*np.hypot(*(err/ab))]
 results[str(ids)]=dict(catalog_flux_ratio=cat_ratios,astrometry_xy_arcsec=[x.arcsec.tolist(),y.arcsec.tolist()],radii_arcsec=rad.tolist(),separation=float(p[0].separation(p[1]).arcsec),opening_deg=float(np.degrees(np.arccos(np.clip(np.dot([x[0].arcsec,y[0].arcsec],[x[1].arcsec,y[1].arcsec])/np.prod(np.hypot(x.arcsec,y.arcsec)),-1,1)))),geometry=geom,band_results={})
 if ctr==1061:
  v=results[str(ids)]
  theta=rad.mean()
  # Conditional SIS checks, not measurement: for exact opposition, larger radius image has the larger flux.
  co=FlatLambdaCDM(H0=67.4,Om0=.315)
  dr=(co.comoving_distance(1.414)-co.comoving_distance(.168))/co.comoving_distance(1.414)
  v['nominal_SIS_context']=dict(theta_arcsec=float(theta),B_over_A_nominal=float(rad[1]/rad[0]),velocity_dispersion_km_s=float(299792.458*np.sqrt(theta*np.pi/648000/(4*np.pi*dr.value))))
  for band in ['F150W','F277W','F356W','F444W']:
   f=next(P.glob('*'+band+'_drz_sci.fits'))
   for split in ('','_split0','_split1'):
    K=fits.getdata(P/'psf'/(band+'_psf'+split+'.fits'))
    for size,broad in [(9,0),(12,.9),(15,1.7)]:
     q=flux(C,tab['MAG_AUTO'],r,d,K,f,size,broad)
     if q is None:continue
     m,cov,*_=q
     v['band_results'][f'{band}:{split or "median"}:{size}:{broad}']={'f':m.tolist(),'se':np.sqrt(np.diag(cov)).tolist(),'B_over_A':float(m[1]/m[0]) if m[0]>0 else None}
 for label in ['F150W']:
  print(ids,'radii',rad,'geometry',geom,'ratio',cat_ratios.get(label))
def clean(v):
 if isinstance(v,dict):return {k:clean(w) for k,w in v.items()}
 if isinstance(v,(list,tuple)):return [clean(w) for w in v]
 if isinstance(v,(float,np.floating)) and not np.isfinite(v):return None
 if isinstance(v,np.generic):return v.item()
 return v
Path('2325-geometry-and-colors.json').write_text(json.dumps(clean(results),indent=2,allow_nan=False)+'\n')
