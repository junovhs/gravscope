from matplotlib.path import Path
from astropy.cosmology import Planck18
import astropy.units as u
from astropy.constants import G,c
import numpy as np,json
d=json.load(open('neighbors.json'))
for s in open('/tmp/lens/gravscope/inputs/BEACON-MAST-fields.tsv'):
 if s.startswith('1526+'):
  f=s.split('\t'); v=list(map(float,f[-1].strip().split()[1:])); p=Path(np.reshape(v,(-1,2))); print(f[0], {k:bool(p.contains_point(z['center'])) for k,z in d.items()})
for x in json.load(open('geometry-tests.json')):
 g=x['fit']; ids=x['ids']
 if not g['n_opposite_parity']: continue
 mods=g['best_conditional_models']; r=[round(k['model_B_over_A_point'],3) for k in mods]; zs,zh=[x['redshifts'][str(i)]['z_a'] for i in (ids[1],ids[0])]
 ds,dl,dls=Planck18.angular_diameter_distance(zs),Planck18.angular_diameter_distance(zh),Planck18.angular_diameter_distance(zh,zs);theta=mods[0]['theta_E']*u.arcsec;th=theta.to_value(u.rad);
 print(ids,g['n_opposite_parity'],g['distances_arcsec'],round(theta.value,3),r,round((c*np.sqrt(th*ds/(4*np.pi*dls))).to_value(u.km/u.s)),round((c*c/(4*G)*(dl*ds/dls)*th**2).to_value(u.Msun),-8),np.round(x['ratios'].get('F444W',[]),3))
