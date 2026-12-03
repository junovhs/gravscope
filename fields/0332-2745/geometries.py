import json,sys,itertools
import numpy as np
from pathlib import Path
from astropy.coordinates import SkyCoord
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'src'))
from highz_pair_test import test_geometry
q=json.load(open('geometry.json'));R={}
for k,d in q.items():
   N={n['id']:n for n in d['neighbors']}
   C=SkyCoord(*d['ref_coordinates'],unit='deg')
   fg=[m for m in d['neighbors'] if m['id'] not in d['ids'] and m['distance_arcsec']<3.5 and (m['mag_auto']<28.8 or (m['distance_arcsec']<.65 and m['mag_auto']<31)) and 0<m['z']['z_a']<8.2]
   if k=='north':
       fg.extend([{'id':'DJA-5638-prism','coordinates':[53.03812855,-27.71177998], 'redshift':'2.409257 archived grade 3'},
                  {'id':'bright-peak','coordinates':[53.03816164,-27.71175963],'redshift':'near DJA 5638'}])
   rr={}
   for a,b in itertools.combinations(d['ids'],2):
       p=np.array([N[a]['coordinates'],N[b]['coordinates']])
       t={}
       for f in fg:
          P=np.concatenate([p,np.asarray(f['coordinates'])[None]],axis=0)
          t[str(f['id'])]=dict(foreground=f,trial=test_geometry(P[:,0],P[:,1]))
       rr[f'{a}-{b}']=t
       print(k,a,b,len(t),[(m,z['trial']['n_opposite_parity'],z['trial']['min_misalignment']) for m,z in t.items() if z['trial']['n_opposite_parity']],flush=True)
   R[k]=rr
Path('positional-tests.json').write_text(json.dumps(R,indent=2,default=float)+'\n')
