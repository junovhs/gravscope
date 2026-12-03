"""Conditional projected Einstein mass; photo-z modes are not measurements."""
import sys,hashlib,json
from pathlib import Path
from astropy.table import Table
from astropy.cosmology import Planck18
from astropy.constants import c,G
from astropy import units as u
source=Path(sys.argv[1]); data=Table.read(source,format='ascii.commented_header',header_start=-1)
with source.open('rb') as s:sha=hashlib.file_digest(s,'sha256').hexdigest()
rows={int(t['id']):t for t in data}
results={}
d=json.load(open('diagnostic.json'))
for k in ('10628','334'):
 q=d[k]; zl,zs=q['zphot'][0][0],sum(v[0] for v in q['zphot'][1:])/2
 dl,ds=map(Planck18.angular_diameter_distance,[zl,zs])
 dls=Planck18.angular_diameter_distance_z1z2(zl,zs)
 vals=[r['theta_E'] for r in q['geometry']['best_conditional_models']]
 theta=[min(vals),max(vals)]
 radius=[(dl*t*u.arcsec).to_value(u.kpc,equivalencies=u.dimensionless_angles()) for t in theta]
 mass=[(c**2/(4*G)*dl*ds/dls* (t*u.arcsec)**2).to_value(u.Msun,equivalencies=u.dimensionless_angles()) for t in theta]
 r=rows[int(k)];fast={x:float(r[x]) for x in ('z','lmass','l68_lmass','u68_lmass')}
 results[k]=dict(zlens_trial=zl,zsource_trial=zs,theta_E_arcsec=theta,radius_kpc=radius,projected_mass_Msun=mass,FAST_model=fast)
Path('mass-gate.json').write_text(json.dumps(dict(fast_url='https://beacon-jwst.s3.us-west-1.amazonaws.com/beacon_0338-0454/fast/beacon_0338-0454_master_eazy.fout',sha256=sha,results=results,
 caveat='Einstein aperture projected gravitating mass conditional on EAZY modes and point model; FAST stellar models are differently defined, and actual redshifts may be substantially different.'),indent=2)+'\n')
