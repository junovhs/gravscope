"""Spectral sanity check at the fixed DAWN redshift, not blind redshift discovery."""
import hashlib,json
from pathlib import Path
import numpy as np
from astropy.io import fits
zs={'DAWN':2.1478627,'nominal_BEACON_photoz':.191}
rest={'Hbeta':.486269,'OIII4960':.496029,'OIII5008':.500824,'Halpha':.656461,'NII6585':.658527,'SII6718':.671829,'SII6733':.673267,'SIII9533':.953321,'PaBeta':1.28216,'PaAlpha':1.87561}
out={}
for path in sorted(Path('.').glob('hlsp_wide*spec1d.fits')):
 ss=dict(sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),apertures={})
 with fits.open(path) as HD:
  ss['metadata']={x:HD[0].header.get(x) for x in ('TARGET','RA','DEC','XPOSURE','DOI','PROPOSID','FILTER','GRATING','NODDING')}
  for h in HD[1:3]:
   D=h.data;lam,f,ef=(np.asarray(D[k],float) for k in ('WAVELENGTH','FLUX','FLUX_ERR'));ok=np.isfinite(lam+f+ef)&(ef>0)
   dmin,dmax=lam[ok].min(),lam[ok].max()
   ss['apertures'][h.name]={}
   for kval,z in zs.items():
    o={}
    for key,l in rest.items():
      p=l*(1+z)
      if not dmin<p<dmax:continue
      step=np.nanmedian(np.diff(lam[np.abs(lam-p)<.04]))
      sig=max(p/(max(45,75*p) if 'prism' in path.name else 2600)/2.355,step*.57)
      scope=np.abs(lam-p)<(.075 if 'prism' in path.name else .014)
      if sum(scope&ok)<7:continue
      valid=scope&ok;xx,yy,ee=lam[valid]-p,f[valid]/1e-20,ef[valid]/1e-20
      narrow=np.exp(-.5*(xx/sig)**2);a=np.c_[narrow,np.ones(len(ee)),xx];aw=a/ee[:,None]
      if np.count_nonzero((np.abs(xx)<1.7*sig))<2:continue
      u1=np.linalg.lstsq(aw,yy/ee,rcond=None)[0];cov=np.linalg.pinv(aw.T@aw);err=np.sqrt(cov[0,0])
      o[key]=dict(um=float(p),fixed_center_diag_sn=float(u1[0]/err),line_amp_e20=float(u1[0]),diag_amp_err_e20=float(err),sigma_um=float(sig),n_core=int(np.count_nonzero(abs(xx)<1.7*sig)))
    ss['apertures'][h.name][kval]=o
 out[path.name]=ss
Path('wide-original-linecheck.json').write_text(json.dumps(out,indent=2)+'\n')
for f,v in out.items():
 print(f)
 for n,rows in v['apertures'].items():
  print(n,{z:{line:round(q['fixed_center_diag_sn'],1) for line,q in d.items()} for z,d in rows.items()})
