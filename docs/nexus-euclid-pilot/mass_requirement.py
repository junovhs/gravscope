"""Conditional enclosed SIS mass for the N2 two-image scale; no stellar mass fit."""
import json
from pathlib import Path
import numpy as np
from astropy.cosmology import FlatLambdaCDM
from astropy import constants as c, units as u
geom=json.loads(Path('repo-export/geometry-and-colours.json').read_text())[0]
cs=FlatLambdaCDM(H0=67.4,Om0=.315)
out=[]
for s in (1.941,1.953):
 l=1.698
 models=[m for m,a in zip(geom['trials']['best_conditional_models'],geom['root_triangle']) if a['matched']]
 te=np.array([m['theta_E'] for m in models])*u.arcsec
 dl=cs.angular_diameter_distance(l); ds=cs.angular_diameter_distance(s); dls=cs.angular_diameter_distance_z1z2(l,s)
 rr=(te.to_value(u.rad)*dl).to(u.kpc)
 mass=((c.c**2/(4*c.G))*te.to_value(u.rad)**2*dl*ds/dls).to(u.Msun)
 sig=(c.c*((te.to_value(u.rad)/(4*np.pi))*(ds/dls))**.5).to(u.km/u.s)
 out.append(dict(z_source=s,z_deflector=l,theta_arcsec=[float(min(te.value)),float(max(te.value))],R_kpc=[float(min(rr.value)),float(max(rr.value))],projected_mass_Msun=[float(min(mass.value)),float(max(mass.value))],SIS_sigma_kms=[float(min(sig.value)),float(max(sig.value))],H0=67.4,Om0=.315))
Path('repo-export/N2-conditional-mass.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
