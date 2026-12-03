from astropy.io import fits
from astropy.coordinates import SkyCoord
from highz_pair_test import flux,color_loss
from pathlib import Path
import itertools,json,numpy as np
T=fits.getdata('catalog.fits',1);S=SkyCoord(T['ra'].astype(float),T['dec'].astype(float),unit='deg')
P=Path('empirical-psfs'); ct=Path('padded');ct.mkdir(exist_ok=True)
for f in Path('stamps').glob('15536-*.fits'):
 a,h=fits.getdata(f,header=True);h['CRPIX1']+=50;h['CRPIX2']+=50
 fits.writeto(ct/f.name,np.pad(a.astype(float),50,constant_values=np.nan),h,overwrite=True)
out={};res={}
for b in (15300,15537,15511,15474):
 target=[15536,b]; ix=[int(np.flatnonzero(T['id']==i)[0]) for i in target]
 s=np.minimum(S[ix[0]].separation(S).arcsec,S[ix[1]].separation(S).arcsec); others=[j for j in np.where((s<1.30)&(T['MAG_AUTO']<29.5))[0] if j not in ix]
 rr=T[ix+others]
 run={}
 for fil in ('F150W','F277W','F356W'):
  z={}
  for psf,rad,width in itertools.product(('','_split0','_split1'),(9,13),(0.0,.9)):
   pf=P/(fil+'_psf'+psf+'.fits')
   if not pf.exists():continue
   q=flux(rr['id'],rr['MAG_AUTO'],rr['ra'].astype(float),rr['dec'].astype(float),fits.getdata(pf),ct/f'15536-{fil}.fits',rad,width)
   if q is None:continue
   F,C,D,M,mask,pos=q; key=f'{psf or "main"}-{rad}-{width}'
   z[key]=dict(flux=F.tolist(),block_covariance=C.tolist(),ratio=float(F[1]/F[0]), sn=(F/np.sqrt(C.diagonal())).tolist())
   if psf=='' and rad==13 and width==0.0:res[f'{b}/{fil}/residual']=D-M;res[f'{b}/{fil}/mask']=mask;res[f'{b}/{fil}/xy']=pos
  if z:
   r=[t['ratio'] for t in z.values()]
   print(b,fil,'n=',len(r),'ratio min-med-max',min(r),np.median(r),max(r),'B S/N range',[min(t['sn'][1] for t in z.values()),max(t['sn'][1] for t in z.values())],flush=True)
  run[fil]=z
 out[str(b)]=dict(neighbor_ids=[int(x) for x in rr['id']],run=run)
Path('psf-compare.json').write_text(json.dumps(out,indent=2)+'\n')
if res:np.savez_compressed('psf-fit-residuals.npz',**res)
