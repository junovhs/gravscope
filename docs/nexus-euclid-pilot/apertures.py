"""Matched fixed-angle direct Webb aperture checks; errors are empirical sky scatter."""
import json
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np
P=json.loads(Path('repo-export/pixel-audit.json').read_text())
trials={'N2':[24914,24781],'N3':[26166,26187,26382]}
out={}
for k,ids in trials.items():
 D={r['id']:r for r in P[k]['webb_nearby']}
 out[k]={}
 for b in ('f090w','f150w','f356w','f444w'):
  with fits.open(Path('io')/f'{k}-{b}-jwst.fits',memmap=False) as h:
   a=np.array(h[0].data,dtype=float);w=np.array(h[1].data,dtype=float)
   wcs=WCS(h[0].header).celestial
   assert 'nanoJansky' in h[0].header['BUNIT'] and h[0].header['BUNIT'].startswith('10.0')
  a=a*.01 # units of 10 nJy → µJy
  sky_native=np.isfinite(a)&np.isfinite(w)&(w>0)
  scale=np.sqrt(np.abs(np.linalg.det(wcs.pixel_scale_matrix)))*3600
  Y,X=np.indices(a.shape)
  masks=[wcs.world_to_pixel(SkyCoord(*p['radec'],unit='deg')) for p in D.values()]
  not_in_obj=np.ones(a.shape,bool)
  for i,p in enumerate(masks):
   xx,yy=p
   r=.44 if list(D.values())[i]['snr'].get('F444W',0) is None or (list(D.values())[i]['snr'].get('F444W',0) or 0)>20 else .29
   not_in_obj&=(np.hypot(X-xx,Y-yy)*scale>r)
  out[k][b]={}
  for rad in (.14,.20,.28):
   # Fourteen-native-pixel center grid at ~8" common sky, independent placement from test positions.
   cov=sky_native & not_in_obj
   apert=[]
   for yy in np.arange(15,a.shape[0]-15,14):
    for xx in np.arange(15,a.shape[1]-15,14):
     d=np.hypot(X-xx,Y-yy)*scale
     ap=d<rad; ring=(d>=.34)&(d<.50)&cov
     if not np.all(cov[ap]) or ring.sum()<30:continue
     apert.append(float(np.sum(a[ap])-np.median(a[ring])*ap.sum()))
   sigma=1.4826*np.median(np.abs(apert-np.median(apert)))
   res={}
   for i in ids:
    x,y=wcs.world_to_pixel(SkyCoord(*D[i]['radec'],unit='deg'))
    d=np.hypot(X-x,Y-y)*scale
    ap=d<rad; ring=(d>=.34)&(d<.50)&cov
    ok=np.all(sky_native[ap]) and np.sum(ring)>=30
    f=float(np.sum(a[ap])-np.median(a[ring])*ap.sum()) if ok else None
    res[str(i)]=dict(flux_uJy=f,noise_uJy=float(sigma),n_blank=len(apert),valid=bool(ok))
   out[k][b][str(rad)]=res
Path('repo-export/local-aperture-check.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
for field,B in out.items():
 for b,r in B.items():
  print(field,b,[(p,{i:round(m['flux_uJy'],3) if m['valid'] else None for i,m in q.items()}) for p,q in r.items()])
