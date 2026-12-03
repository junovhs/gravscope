"""Existing matched PSF photometry and compactness checks in already acquired full bands."""
import json
from pathlib import Path
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from highz_pair_test import flux
P=Path('0015-3034'); S=Path('psf')
T=fits.getdata(next(P.glob('*master.fits')))
I={int(k):i for i,k in enumerate(T['id'])}
C=SkyCoord(T['ra'].astype(float),T['dec'].astype(float),unit='deg')
pairs=list(dict.fromkeys(tuple(map(int,x.split()[1:])) for x in Path("cases0015.txt").read_text().splitlines()))
pairs.append((3690,3734))
out={}
for a,b in pairs:
 p,q=I[a],I[b];d1=C.separation(C[p]).arcsec;d2=C.separation(C[q]).arcsec
 keep=np.where(((d1<.65)|(d2<.65))&(T['MAG_AUTO']<28.8))[0]
 near=[k for k in keep if k not in (p,q)]; rr=T[[p,q,*near]]
 out[f'{a}/{b}']={}
 for B in ('F150W','F277W','F356W'):
  f=next(P.glob('*'+B+'_drz_sci.fits'))
  for split in ('','_split0','_split1'):
   K=fits.getdata(S/(B+'_psf'+split+'.fits'))
   for size,broad in ((8,0),(12,0),(12,.9)):
    v=flux(T,rr['MAG_AUTO'],rr['ra'].astype(float),rr['dec'].astype(float),K,f,size,broad)
    if v is None:continue
    m,cov,*_=v
    k=f'{B}:{split or "median"}:{size}:{broad}'
    out[f'{a}/{b}'][k]={'f':m.tolist(),'se':np.sqrt(np.diag(cov)).tolist(),'ratio':float(m[1]/m[0]) if abs(m[0])>1e-8 else None}
Path('local-psf-photometry.json').write_text(json.dumps(out,indent=2,allow_nan=False))
art=[9760,9767,9795,9861,10240,10484,10642,10494,3690,3734,13000,12964,12947,7618,7611]
report={}
for B in ('F277W','F356W'):
 med=fits.getdata(S/(B+'_psf.fits'))
 yy,xx=np.mgrid[-24:25,-24:25]
 model=float(med[24,24]/med[xx**2+yy**2<=16].sum())
 with fits.open(next(P.glob('*'+B+'_drz_sci.fits')),memmap=True) as h:
  arr=h[0].data;W=WCS(h[0].header).celestial
  for a in art:
   x,y=map(lambda r:round(float(r)),W.world_to_pixel(C[I[a]])); sub=np.array(arr[y-8:y+9,x-8:x+9],float)
   if sub.shape!=(17,17):continue
   yy1,xx1=np.mgrid[-8:9,-8:9];d=np.hypot(xx1,yy1)
   sky=np.median(sub[(d>=5)&(d<=8)])
   st=sub-sky
   sm=float(np.sum(np.maximum(st[d<=4],0)))
   mx=float(np.max(st[d<=2]))
   if sm>0:report[f'{a}:{B}']={'peak_over_positive_4px_sum':mx/sm,'reference_psf_center_over_4px_sum':model}
Path('compactness-artifacts.json').write_text(json.dumps(report,indent=2))
