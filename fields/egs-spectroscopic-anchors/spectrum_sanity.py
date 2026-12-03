from pathlib import Path
import json,hashlib
import numpy as np
from astropy.io import fits

records=[]
setup=[
 ('7298',7.175885,'rubies-egs52-v4','g395m-f290lp_4233_1538',.004),
 ('105',11.471203449478772,'egs-nelsonx-v4','prism-clear_4106_60147',.034),
 ('146',5.01332,'capers-egs53-v4','prism-clear_6368_88714',.027)]
lines={'OII_3727':.37275,'Hbeta':.48627,'OIII_5008':.500824,'Halpha':.656461}
def estimate(x,g):
 w=x['wave']; y=x['flux'];e=x['err']
 u=np.isfinite(w+y+e)&(e>0)&g
 if not u.any():return None
 q=1/(e[u]**2);return dict(mean_uJy=float(np.dot(q,y[u])/q.sum()),diag_stderr_uJy=float(1/np.sqrt(q.sum())),n=int(u.sum()))
for m,z,root,ext,half in setup:
 nm=root+'_'+ext+'.spec.fits'
 p=Path('spectra')/nm
 with fits.open(p) as h: 
  x=h['SPEC1D'].data.copy();s=h['SLITS'].data
  centers=np.unique([(float(r['source_ra']),float(r['source_dec'])) for r in s],axis=0).tolist()
 w=x['wave']
 rec=dict(source=m,adopted_archive_z=z,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
          url='https://s3.amazonaws.com/msaexp-nirspec/extractions/'+root+'/'+nm,source_slit_centers=centers)
 for line,restwave in lines.items():
  wave=restwave*(1+z)
  sel=np.abs(w-wave)
  peak=estimate(x,sel<half)
  cn=estimate(x,(sel>1.4*half)&(sel<3.4*half))
  if peak is not None and cn is not None:
   diff=peak['mean_uJy']-cn['mean_uJy']; sig=np.hypot(peak['diag_stderr_uJy'],cn['diag_stderr_uJy'])
   rec[line]=dict(wavelength_um=wave,peak=peak,sideband=cn,sideband_sub_flux_uJy=diff,diag_snr=float(diff/sig))
 if m=='105':
  rec['continuum']=dict(below=estimate(x,(w>1.30)&(w<1.45)),above=estimate(x,(w>1.62)&(w<1.95)))
 records.append(rec)
Path('spectrum-sanity.json').write_text(json.dumps(records,indent=2)+'\n')
for r in records:
 print(r['source'],[(k, round(r[k]['diag_snr'],1)) for k in lines if k in r],r.get('continuum'))
