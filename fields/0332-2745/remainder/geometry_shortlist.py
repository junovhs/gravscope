import json,sys
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3] / 'src'))
from highz_pair_test import test_geometry
q=json.load(open('geometry.json'));R={}
for k,bids in {'a8259':[8170,7952],'a9828':[9823,9565],'a13954':[13941,13912],'a18704':[19793,18302],'a9353':[9448]}.items():
   d=q[k];N={n['id']:n for n in d['neighbors']};a=d['ids'][0];A=N[a]
   fg=[m for m in d['neighbors'] if m['id']!=a and 0<m['z']['z_a']<A['z']['z_a'] and (m['distance_arcsec']<1.6 and m['mag_auto']<30 or m['distance_arcsec']<2.5 and m['mag_auto']<27 or m['id']==7829)]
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
