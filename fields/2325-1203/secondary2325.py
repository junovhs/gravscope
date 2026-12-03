"""Position and color tests for visually nearest pair alternatives around other published objects."""
import json
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from highz_pair_test import test_geometry
d=json.load(open('neighbors.json')); k={v['id']:v for h in d.values() for v in h['neighbors']}
cases=[(404,492,539),(404,492,441),(404,492,532),(1536,1657,1594),(1594,1657,1536),(7920,7977,7923),(7923,7977,7920)]
out=[]
for l,a,b in cases:
 q=[k[x] for x in (a,b,l)]
 g=test_geometry([x['ra'] for x in q],[x['dec'] for x in q])
 c=SkyCoord([x['ra'] for x in q],[x['dec'] for x in q],unit='deg')
 xx,yy=c[2].spherical_offsets_to(c[:2]);w=np.array([xx.arcsec,yy.arcsec]).T
 angle=float(np.degrees(np.arccos(np.clip(w[0]@w[1]/np.prod(np.linalg.norm(w,axis=1)),-1,1))))
 ca=k[a];cb=k[b]
 r={}
 for bd,v in ca['phot'].items():
  f,e=v['f'],v['e'];G,E=cb['phot'][bd]['f'],cb['phot'][bd]['e']
  if e>0 and E>0 and f>2*e:r[bd]=[G/f,float(np.hypot(E/f,G*e/f**2))]
 out.append(dict(ids=[l,a,b],angle_degree=angle,fit=g,ratios=r))
 print((l,a,b), round(angle,2),g['n_opposite_parity'],g['min_misalignment'],r,flush=True)
Path('secondary-tests.json').write_text(json.dumps(out,indent=2,default=float,allow_nan=False))
