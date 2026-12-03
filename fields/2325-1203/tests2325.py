"""Catalog center position-only diagnostics for the pair; mass values conditional on catalog priors."""
import json
from pathlib import Path
from astropy.cosmology import Planck18
from astropy.coordinates import SkyCoord
from astropy.constants import G,c
from astropy import units as u
import numpy as np
from highz_pair_test import test_geometry
n=json.load(open('neighbors.json'))
key='pair'; v={j['id']:j for j in n[key]['neighbors']}; a,b=[v[i] for i in (1556,1602)]
sepa=SkyCoord(a['ra'],a['dec'],unit='deg').separation(SkyCoord(b['ra'],b['dec'],unit='deg')).arcsec
z_s=7.35
def sis(z_l, theta):
 ds=Planck18.angular_diameter_distance(z_s)
 dl=Planck18.angular_diameter_distance(z_l)
 dls=Planck18.angular_diameter_distance_z1z2(z_l,z_s)
 theta=np.deg2rad(theta/3600)
 return {'sigma_km_s':float((c*np.sqrt(theta*ds/(4*np.pi*dls))).to_value(u.km/u.s)), 'projected_msun':float((c*c/(4*G)*(dl*ds/dls)*theta**2).to_value(u.Msun))}
def ratios(a,b):
 out={}
 for key,g in a['phot'].items():
  fa,ea=g['f'],g['e'];fb,eb=[b['phot'][key][i] for i in ('f','e')]
  if min(ea,eb)>0 and fa>0.0:out[key]=[fb/fa,float(np.hypot(eb/fa,ea*fb/fa**2))]
 return out
r=ratios(a,b)
out=[]
for h in v.values():
 if h['id'] in (a['id'],b['id']):continue
 z_l=h['z']['z_a']; coords=[a,b,h]
 gg=test_geometry([x['ra'] for x in coords],[x['dec'] for x in coords])
 ll=SkyCoord([d['ra'] for d in coords],[d['dec'] for d in coords],unit='deg')
 e,f=ll[2].spherical_offsets_to(ll[:2]); xy=np.array([e.arcsec,f.arcsec]).T; opening=float(np.degrees(np.arccos(np.clip(xy[0]@xy[1]/np.prod(np.linalg.norm(xy,axis=1)),-1,1))))
 fits=gg['best_conditional_models']; t0=fits[0]['theta_E'] if fits else sepa/2
 case={'h':h['id'],'midpoint_sep':h['separation'],'mag':h['mag'],'best_z_l':z_l,'coords_pair_angle':opening,'geometry':gg,'conditional_SIS_at_best_model_or_half_separation_if_no_fit':sis(z_l,t0), 'abs_approx_no_K_correction':h['mag']-Planck18.distmod(z_l).value}
 out.append(case)
 print(h['id'],round(h['separation'],3),h['mag'],z_l,round(opening,2),gg['n_opposite_parity'],gg['min_misalignment'], [round(m['model_B_over_A_point'],3) for m in fits[:5]],case['conditional_SIS_at_best_model_or_half_separation_if_no_fit'],flush=True)
print('pair separation',sepa,'B/A with propagated catalog errors',r,flush=True)
Path('pair-tests.json').write_text(json.dumps({'published_pair': [1556,1602],'separation_arcsec':sepa,'catalog_ratios':r,'tested_hosts':out},indent=2,default=float,allow_nan=False))
