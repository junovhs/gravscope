"""Position and color tests for visually nearest pair alternatives around other published objects."""
import json
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from highz_pair_test import test_geometry
d=json.load(open('neighbors.json')); k={v['id']:v for h in d.values() for v in h['neighbors']}
cases=[(h,a,b) for a,focus in (
    (9252,{10890:(9927,8981,9273,9081),9327:(9273,8981,9927,9081)}),
    (20223,{21144:(21110,20256,20226,18656),20226:(21110,20256,21144),20672:(21110,21144,20256),18656:(21110,20256),18345:(21110,)}))
    for h,B in focus.items() for b in B]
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
 out.append(dict(ids=[l,a,b],angle_degree=angle,fit=g,ratios=r, redshifts={str(i):k[i]['z'] for i in (l,a,b)}, catalog_mags={str(i):k[i]['mag'] for i in (l,a,b)}))
 print((l,a,b), round(angle,2),g['n_opposite_parity'],g['min_misalignment'],r,flush=True)
Path('geometry-tests.json').write_text(json.dumps(out,indent=2,default=float,allow_nan=False))
