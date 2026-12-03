"""Screen fixed catalog positions for the 10 paired predictions; not a joint model fit."""
import csv, json, math
from pathlib import Path
from astropy.table import Table
from astropy.io import fits
from astropy.coordinates import SkyCoord
import numpy as np
from highz_pair_test import test_geometry
P=Path('0442-4613')
C=fits.getdata(next(P.glob('*master.fits')),1); T=Table.read(next(P.glob('*zout')),format='ascii.commented_header')
I={int(v):i for i,v in enumerate(C['id'])}; J={int(v):i for i,v in enumerate(T['id'])}
pos=SkyCoord(C['ra'],C['dec'],unit='deg')
B=('F090W','F115W','F150W','F277W','F356W','F444W')
pfields=lambda b: ('f_JWST_NIRCAM_MULTIPLE_'+b,'e_JWST_NIRCAM_MULTIPLE_'+b)
def cat(i):
 o=C[I[i]]; t=T[J[i]]
 return {'id':i,'ra':float(o['ra']),'dec':float(o['dec']),'mag':float(o['MAG_AUTO']),'class_star':float(o['class_star']),
         'photoz':[float(t[q]) for q in ('z_a','l68','u68','odds')],
         'fluxerr':{b:[float(o[x]) for x in pfields(b)] for b in B}}
def trial(h,a,b,name):
 s=[I[q] for q in (a,b,h)]; q=pos[s]
 dx,dy=q[2].spherical_offsets_to(q[:2]); coords=np.array([dx.arcsec,dy.arcsec]).T
 norms=np.linalg.norm(coords,axis=1); opening=float(np.degrees(np.arccos(np.clip(coords[0]@coords[1]/np.prod(norms),-1,1))))
 G=test_geometry(C['ra'][s],C['dec'][s]); rs={}
 for band in B:
  va,ea=cat(a)['fluxerr'][band]; vb,eb=cat(b)['fluxerr'][band]
  if min(ea,eb)<=0 or va<=2*ea: continue
  rs[band]=[vb/va,math.hypot(eb/va,ea*vb/va**2)]
 return dict(name=name,order=[h,a,b],distance_arcsec=list(norms),opening_deg=opening,params=G,fluxratios=rs,catalog={str(j):cat(j) for j in (h,a,b)})
rows=[]
for rank,r in enumerate(csv.DictReader(open(P/'pairs.csv')),1):
 h,a,b=map(lambda k:int(r[k]),('id','id1','id2'))
 rows.append(trial(h,a,b,f'catalog pair #{rank}'))
for (h,a,b) in ((8234,8264,7935),(7935,8264,8234),(17873,18949,18305),(17873,18949,18303),(9143,9083,9057),(3769,3870,3856),(3769,3870,3741)):
 rows.append(trial(h,a,b,'auxiliary EAZY neighborhood'))
def clean(x):
 if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v) for v in x]
 if isinstance(x,(np.floating,float)) and not np.isfinite(x): return None
 return x
Path('positional-all-tests.json').write_text(json.dumps(clean(rows),indent=2,default=float,allow_nan=False))
for q in rows:
 g=q['params']
 print(q['name'],q['order'],np.round(q['distance_arcsec'],3),round(q['opening_deg'],2),g.get('n'),g.get('n_opposite_parity'),g.get('min_misalignment'),np.round([q['catalog'][str(j)]['photoz'][0] for j in q['order']],3),{k:np.round(v,2) for k,v in q['fluxratios'].items()})
