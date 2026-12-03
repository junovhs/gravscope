import json,sys
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'src'))
from highz_pair_test import test_geometry
q=json.load(open('geometry.json'));R={}
for k,bids in {'a17529':[17407],'a18718':[18826],'a16743':[16977],'a24726':[24219]}.items():
   d=q[k];N={n['id']:n for n in d['neighbors']};a=d['ids'][0];A=N[a]
   fg=[m for m in d['neighbors'] if m['id']!=a and 0<m['z']['z_a']<A['z']['z_a'] and (m['distance_arcsec']<1.55 and m['mag_auto']<30 or m['distance_arcsec']<2.25 and m['mag_auto']<26.5)]
   rr={}
   for b in bids:
       p=np.array([N[a]['coordinates'],N[b]['coordinates']])
       t={}
       for f in fg:
          if f['id']==b:continue
          P=np.concatenate([p,np.asarray(f['coordinates'])[None]],axis=0)
          t[str(f['id'])]=dict(foreground=f,trial=test_geometry(P[:,0],P[:,1]))
       rr[f'{a}-{b}']=t
       print(k,a,b,len(t),[(m,z['trial']['n_opposite_parity'],z['trial']['min_misalignment']) for m,z in t.items() if z['trial']['n_opposite_parity']],flush=True)
   R[k]=rr
Path('positional-shortlist.json').write_text(json.dumps(R,indent=2,default=float)+'\n')
