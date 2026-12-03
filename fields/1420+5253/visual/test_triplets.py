"""Post-visual seed checks; point-image consistency, not a pixel-level lens fit."""
import csv, json, sys, warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from astropy.coordinates import SkyCoord
from astropy.table import Table
from highz_pair_test import test_geometry, flux, BANDS
warnings.filterwarnings('ignore',category=FITSFixedWarning)
p=Path(sys.argv[1]); out={}
data=fits.getdata(next(p.glob('*master.fits')),1)
z=Table.read(next(p.glob('*zout')),format='ascii.commented_header')
lookup={int(t['id']):i for i,t in enumerate(data)}
ztab={int(t['id']):t for t in z}
usepsf=Path('psf')
w=WCS(fits.getheader(next(p.glob('*F150W_drz_sci.fits')))).celestial
ra,dec=w.pixel_to_world_values(data['x']-1,data['y']-1)
sky=SkyCoord(ra,dec,unit='deg')
arr={}
for a in sys.argv[2:]:
 host,i,j=map(int,a.split(','))
 ind=[lookup[k] for k in (i,j,host)]
 dist=sky[ind[2]].separation(sky[ind[:2]]).arcsec
 fit=test_geometry(ra[ind],dec[ind])
 nearby=np.where(((sky.separation(sky[ind[0]]).arcsec<.6)|(sky.separation(sky[ind[1]]).arcsec<.6))&(data['MAG_AUTO']<29))[0]
 nis=ind+[t for t in nearby if t not in ind]
 row=dict(ids=[host,i,j],coords=sky[ind].icrs.to_string('decimal',precision=9),
          distances=dist.tolist(),geometry=fit,
          zphot=[[float(ztab[k][f]) for f in ('z_a','l68','u68')] for k in (host,i,j)],
          bands={},native_psf_checks={})
 for b in BANDS:
  f,e=[data[f'{t}_JWST_NIRCAM_MULTIPLE_{b}'][ind[:2]].astype(float) for t in ('f','e')]
  row['bands'][b]=[f.tolist(),e.tolist()]
  if not (usepsf/f'{b}_psf.fits').exists():continue
  fitresults=[]
  for split in ('','_split0','_split1'):
   fn=usepsf/f'{b}_psf{split}.fits'
   if not fn.exists():continue
   K=fits.getdata(fn)
   for radius,broad in ((9,0),(12,.9),(15,1.7)):
    try:ans=flux(data,data['MAG_AUTO'][nis],ra[nis],dec[nis],K,next(p.glob(f'*{b}_drz_sci.fits')),radius,broad)
    except ValueError:continue
    if ans is None:continue
    amp,cov,d,m,mask,xy=ans
    e=np.sqrt(np.diag(cov))
    fitresults.append(dict(split=split,radius=radius,broad=broad,amp=amp.tolist(),errors=e.tolist(),
                     ratio=float(amp[1]/amp[0]) if amp[0]>0 else None))
    if radius==12 and split=='':arr.update({f'{host}_{b}_{k}':np.asarray(v) for k,v in
                          zip(('observed','model','mask','xy'),(d,m,mask,xy))})
  row['native_psf_checks'][b]=fitresults
 out[host]=row
 print(host,[i,j],dist,fit['n_opposite_parity'],flush=True)
def clean(x):
 if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v) for v in x]
 if isinstance(x,(float,np.floating)) and not np.isfinite(x):return None
 return x.item() if isinstance(x,np.generic) else x
Path('diagnostic.json').write_text(json.dumps(clean(out),indent=2,allow_nan=False)+'\n')
np.savez_compressed('native-template-residuals.npz',**arr)
