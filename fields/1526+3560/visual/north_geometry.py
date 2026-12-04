import sys,json,math,time
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.table import Table
from highz_pair_test import test_geometry
P=Path('1526+3560')
C=fits.getdata(next(P.glob('*master.fits')),1)
Z=Table.read(next(P.glob('*zout')),format='ascii.commented_header')
CI={int(k): j for j,k in enumerate(C['id'])}; ZI={int(row['id']):row for row in Z}
sel=(12855,16607,7691,9072,13375,18791,14099,18253)
base=Path('north-visual')
pk={r['id']:r['pair'][:2] for r in json.loads((base/'selection.json').read_text())['accepted']['pairs']}
B=('F090W','F115W','F150W','F277W','F356W','F444W')
records=[]
for lens in sel:
 a,b=pk[lens]
 ra,dec=zip(*[(float(C['ra'][CI[j]]),float(C['dec'][CI[j]])) for j in (a,b,lens)])
 g=test_geometry(list(ra),list(dec))
 gg={k:v for k,v in g.items() if k!='best_conditional_models'}
 pred=[r['model_B_over_A_point'] for r in g['best_conditional_models']]
 ratio={}
 for band in B:
  f,e=(C[m+'_JWST_NIRCAM_MULTIPLE_'+band] for m in ('f','e'))
  i,j=CI[a],CI[b]
  if f[i]>2*e[i] and min(e[i],e[j])>0: ratio[band]=(float(f[j]/f[i]),float(np.hypot(e[j]/f[i],f[j]*e[i]/f[i]**2)))
 zs={k:[float(ZI[k][col]) for col in ('z_a','l68','u68','z_spec')] for k in (lens,a,b)}
 item=dict(lens=lens,A=a,B=b,positions=dict(zip((a,b,lens),zip(ra,dec))),geometry=gg,ratios=ratio,z=zs,pred=list(map(float,pred)),root_counts=[len(r['roots']) for r in g['best_conditional_models']])
 print(json.dumps(item),flush=True)
 item['geometry']=g;records.append(item)
(base/'conditional-pair-geometry.json').write_text(json.dumps(records,indent=2)+'\n')

