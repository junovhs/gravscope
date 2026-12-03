from astropy.io import fits
from pathlib import Path
import numpy as np
import json
from scipy.ndimage import median_filter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def Wfit(x,y,w,X,j=None):
 if j is None:j=np.ones(len(x),bool)
 cov=np.linalg.pinv((X[j].T*w[j])@X[j],rcond=1e-12)
 par=cov@((X[j].T*w[j])@y[j]); return par, np.sqrt(np.maximum(np.diag(cov),0))
rr=json.load(open('out/spectrum-receipts.json'))
zz={'39987':.93765,'70629':9.84,'136645':10.562,'89251':2.47564,'89601':8.8225}
obj=[]
fig,ax=plt.subplots(len([r for r in rr if 'error' not in r]),1,figsize=(10,10),sharex=True)
for r,a in zip([r for r in rr if 'error' not in r],ax):
 f=fits.open(Path('in')/r['file'])
 d=f['SPEC1D'].data
 lam=np.array(d['wave']).astype(float); flux=np.array(d['flux']).astype(float); err=np.array(d['err']).astype(float)
 bad=~np.isfinite(flux)|~np.isfinite(err)|(err<=0)|(d['npix']<=0)
 y=np.where(bad,np.nan,flux)
 a.plot(lam,y,lw=.7);a.grid(alpha=.2)
 a.set_title(r['file'],fontsize=7)
 rec=dict(file=r['file'],qualifying_npix=int((~bad).sum()),source_id=r['srcid'])
 z=zz[r['srcid']]
 if z<3:
  Z={}
  for line,rest in [('OII',.37275),('Hb',.48627),('OIII_4960',.49603),('OIII_5008',.500824),('Ha',.656461)]:
   c=rest*(1+z)
   i=int(np.argmin(abs(lam-c))); step=np.median(np.diff(lam[max(0,i-2):i+3]))
   ix=(abs(lam-c)<6*step)&~bad
   if ix.sum()<=5:continue
   x=lam[ix];y=flux[ix];w=1/err[ix]**2
   p,e=Wfit(x,y,w,np.column_stack([np.ones(len(x)),x-c,np.exp(-0.5*((x-c)/(1.1*step))**2)]))
   a.axvline(c,color='green',lw=.8)
   Z[line]={'lambda_um':c,'fixed_amplitude_microJy':float(p[2]),'formal_snr':float(p[2]/e[2])}
  rec['fixed_catalog_redshift_line_checks']=Z
 else:
  R={}
  for zkind,z in [('published',z),('dja',float(r['z']))]:
   c=.121567*(1+z)
   for name,l,h in [('blue',c-.16,c-.025),('red',c+.025,c+.16)]:
    j=(lam>=l)&(lam<h)&~bad
    if j.sum()==0:continue
    w=1/err[j]**2
    u=float((flux[j]*w).sum()/w.sum()); e=float(1/np.sqrt(w.sum()))
    R[zkind+'_'+name]={'lambda_um':[l,h],'N':int(j.sum()),'weighted_flux_microJy':u,'formal_error_microJy':e}
   a.axvline(c,color='red' if zkind=='published' else 'green',lw=.8)
  rec['break_window_checks']=R
 ys=y=np.where(bad,np.nan,flux)
 a.set_ylim(*np.nanpercentile(ys,[3,98]))
 obj.append(rec)
ax[-1].set_xlabel('Observed wavelength (µm)')
ax[-1].set_xlim(.60,5.35)
fig.tight_layout()
fig.savefig('out/PRIMER-UDS-spectral-check.jpg',dpi=140,pil_kwargs={'quality':86})
Path('out/spectrum-checks.json').write_text(json.dumps(obj,indent=2)+'\n')
for q in obj:
 print(q['source_id'],q['file'],q.get('fixed_catalog_redshift_line_checks',q.get('break_window_checks')))
