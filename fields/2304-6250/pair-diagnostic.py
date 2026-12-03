from astropy.io import fits
from astropy.coordinates import SkyCoord
import numpy as np,json
from pathlib import Path
from highz_pair_test import test_geometry
T=fits.getdata('catalog.fits',1); I={int(q):k for k,q in enumerate(T['id'])}; C=SkyCoord(T['ra'].astype('float64'),T['dec'].astype('float64'),unit='deg')
cases=((25548,25530,25570),(25548,25539,25570),(25548,25471,25520),(22812,22777,22736),(31801,31743,31772),(31801,31386,31772))
bb=('F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W')
out={}
for a,b,h in cases:
 r=T[[I[a],I[b],I[h]]]; q=C[[I[a],I[b],I[h]]]
 va=np.array([x.arcsec for x in q[2].spherical_offsets_to(q[0])]);vb=np.array([x.arcsec for x in q[2].spherical_offsets_to(q[1])])
 geom=test_geometry(r['ra'].astype(float),r['dec'].astype(float))
 banddata={}
 for c in bb:
  m={}
  for j in [0,1,2,3]:
   f=r[f'flux_aper_{j}_JWST_NIRCAM_MULTIPLE_{c}'][:2].astype(float);e=r[f'fluxerr_aper_{j}_JWST_NIRCAM_MULTIPLE_{c}'][:2].astype(float)
   m[j]={'compared_flux':f.tolist(),'errors':e.tolist(),'SNR':(f/e).tolist(),'ratio_B_over_A':float(f[1]/f[0])}
  banddata[c]=m
 out[f'{a}/{b}/{h}']={'opening_deg':float(np.rad2deg(np.arccos(va@vb/np.linalg.norm(va)/np.linalg.norm(vb)))),'sep_a_h':float(np.linalg.norm(va)),
 'sep_b_h':float(np.linalg.norm(vb)),'min_astrometry_resid':geom['min_misalignment'],'n_close_astrometry':geom['n_close_astrometry'],'n_opposite_parity':geom['n_opposite_parity'],
 'n_priors':geom['n'],'banddata':banddata}
 print(a,b,h,'angle/sep',out[f'{a}/{b}/{h}']['opening_deg'],np.linalg.norm(va),np.linalg.norm(vb),geom['n_close_astrometry'],geom['n_opposite_parity'],[round(banddata[c][1]['ratio_B_over_A'],2) for c in bb],flush=True)
Path('pairs-diagnostic.json').write_text(json.dumps(out,indent=2)+'\n')
