"""Conditional circularized scale requirements; these are not measured masses."""
import json,numpy as np
from pathlib import Path
from astropy.cosmology import FlatLambdaCDM
d=FlatLambdaCDM(H0=67.4,Om0=.315)
rows=[]
for q in json.loads(Path('positional-tests.json').read_text()):
 h,a,b=q['order'];Z=[q['catalog'][str(i)]['photoz'][0] for i in (h,a,b)];z=Z[0]; s=(Z[1]+Z[2])/2
 theta=np.array([r['theta_E'] for r in q['params']['best_conditional_models']])
 M={'host':h,'photoz_lens':z,'z_source_anchor_average':s,'sampled_SIE_angles_arcsec':[float(theta.min()),float(theta.max())]}
 if s>z:
  D=d.angular_diameter_distance(z).value; r=d.angular_diameter_distance_z1z2(z,s).value/d.angular_diameter_distance(s).value
  t=theta[[np.argmin(theta),np.argmax(theta)]]/206264.80625
  M.update({'Dls_over_Ds':r,'projected_radius_kpc':(1000*D*t).tolist(),'mass_solar':(299792.458**2*1000*D*t*t/(4*4.30091727e-6*r)).tolist(),'equivalent_SIS_sigma_kms':(299792.458*np.sqrt(t/(4*np.pi*r))).tolist()})
 rows.append(M)
Path('conditional-physical-scales.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
