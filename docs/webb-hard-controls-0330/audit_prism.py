"""Describe released NIRSpec samples without fitting or deblending the lens hypothesis."""
import csv,hashlib,json
from pathlib import Path
import numpy as np
from astropy.io import fits
p=Path('ring-prism.fits')
doc=json.loads(Path('../gravscope-corpus-2230/canucs-preflight/prism.json').read_text())['data']
row=next(r for r in doc if r[2]==3100560 and r[0]=='macs0416-v4')
z=float(row[22]); g=int(row[23])
with fits.open(p,checksum=True) as h:
 d=h['SPEC1D'].data
 w=np.asarray(d['wave'],float);f=np.asarray(d['flux'],float);e=np.asarray(d['err'],float)
 slit=h['SLITS'].data
 targets=sorted({(int(r['source_id']),float(r['source_ra']),float(r['source_dec'])) for r in slit})
 q=h['SCI'].data;wt=h['WHT'].data
 assert q.shape==wt.shape and q.shape[-1]==len(w)
 tok=np.isfinite(w+f+e)&(e>0)
 lines={}
 for name,l in {'Halpha_NII_complex':.656461,'SII_6716_6731_blend':.67236,'SIII_9069':.90711,'SIII_9531':.95332,'HeI_10830':1.08333}.items():
  expected=l*(1+z)
  inward=np.flatnonzero(tok&(np.abs(w-expected)<.022))
  if len(inward):
   k=inward[np.argmax(f[inward]/e[inward])]
   lines[name]={'observer_expected_mu_m':expected,'peak_wavelength_mu_m':w[k],'flux_uJy':f[k],'error_uJy':e[k],'raw_flux_over_error':f[k]/e[k]}
 out={'url':'https://s3.amazonaws.com/grizli-canucs/nirspec/macs0416-v4/macs0416-v4_prism-clear_1208_3100560.spec.fits',
 'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'release_z_adopted':z,'release_quality':g,'matched_targets':targets,
 'original_exposures_in_slit_table':len(slit),'sample_count':len(w),'nearest_line_raw_bins':lines,
 'caveat':'Descriptive raw flux/error in the highest bin of each expected small window; continuum and blends not separated, no new redshift fit, no inference about a separately resolved foreground.'}
Path('prism-audit.json').write_text(json.dumps(out,indent=2)+'\n')
with open('prism-spectrum.csv','w',newline='') as f0:
 z0=csv.writer(f0);z0.writerow(['wave_um','flux_uJy','error_uJy']);z0.writerows(zip(w,f,e))
print(json.dumps(out,indent=2))
