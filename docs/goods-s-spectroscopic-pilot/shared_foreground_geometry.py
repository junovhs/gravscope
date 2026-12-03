"""Distinct secure source rows sharing a possible foreground; bounded SIE+shear test."""
import argparse,hashlib,itertools,json
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from highz_pair_test import test_geometry
p=argparse.ArgumentParser(); p.add_argument('selection',type=Path); p.add_argument('out',type=Path);a=p.parse_args()
s=json.loads(a.selection.read_text())['selected'];co=lambda o:SkyCoord(o['ra'],o['dec'],unit='deg')
z=[]
for i,j in itertools.combinations(range(len(s)),2):
 x,y=s[i],s[j]
 if x['deflector']['id']!=y['deflector']['id']:continue
 A,B,L=(x['src'],y['src'],x['deflector'])
 b1,b2,l=map(co,(A,B,L))
 d=abs(A['z']-B['z'])/(1+(A['z']+B['z'])/2)
 out=dict(cases=[i+1,j+1],components=[A,B,L],pair_separation_arcsec=float(b1.separation(b2).arcsec),
     center_opening_deg_deg=abs(float((l.position_angle(b1)-l.position_angle(b2)).wrap_at('180deg').degree)),
     delta_z_over_one_plus_z=float(d),same_z_heuristic=bool(d<.002))
 if d<.002:
  rr=np.array([q['ra'] for q in (A,B,L)]);dd=np.array([q['dec'] for q in (A,B,L)])
  out['geometry']=test_geometry(rr,dd)
 z.append(out)
 print(out['cases'],out['center_opening_deg_deg'],out.get('geometry',{}).get('n_opposite_parity','z rejected'))
a.out.write_text(json.dumps(z,indent=2,allow_nan=False)+'\n')
