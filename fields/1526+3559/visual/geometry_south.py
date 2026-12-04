from pathlib import Path
import csv,json
from astropy.io import fits
from astropy.table import Table
import numpy as np
from highz_pair_test import test_geometry
p=Path('1526+3559')
c=fits.getdata(next(p.glob('*master.fits')),1)
lut={int(r['id']):r for r in c}
z=Table.read(next(p.glob('*.zout')),format='ascii.commented_header')
zs={int(r['id']):[float(r[k]) for k in ('z_a','l68','u68')] for r in z}
cases=[(16689,18473,16503),(2013,1857,1998),(3355,3285,2988),(16145,17550,17161),(7837,7729,7501),(7227,7342,7331)]
out=[]
for l,a,b in cases:
 q=[lut[i] for i in (a,b,l)]
 g=test_geometry([v['ra'] for v in q],[v['dec'] for v in q])
 ratios={}
 for band in ('F090W','F115W','F150W','F277W','F356W','F444W'):
  f,e=[f'{x}_aper_0_JWST_NIRCAM_MULTIPLE_{band}' for x in ('flux','fluxerr')]
  if q[0][f]>2*q[0][e]>0 and q[1][e]>0:
   r=q[1][f]/q[0][f]; se=np.hypot(q[1][e],r*q[0][e])/q[0][f]; ratios[band]=[float(r),float(se)]
 out.append(dict(ids=[l,a,b],eazy=[zs.get(i) for i in (l,a,b)],ratios=ratios,geometry=g))
 print([l,a,b],g['distances_arcsec'],g['n_opposite_parity'],[round(v['model_B_over_A_point'],3) for v in g['best_conditional_models']],ratios,flush=True)
Path('export/geometry.json').write_text(json.dumps(out,indent=2,default=float,allow_nan=False)+'\n')
