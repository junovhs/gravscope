from pathlib import Path
import json,hashlib
from astropy.io import fits
from astropy.wcs import WCS
from astropy.cosmology import Planck18
from astropy.constants import c,G
from astropy import units as u
S=Path('field'); P=Path('repo-export')
r=json.loads((P/'native-inputs.json').read_text())
f=S/'host-fast.fout'
with f.open('rb') as z: a=hashlib.file_digest(z,'sha256').hexdigest()
r.append(dict(path=f.name,url='https://beacon-jwst.s3.us-west-1.amazonaws.com/beacon_0860p3857/fast/beacon_0860p3857_master_eazy.fout',size=f.stat().st_size,sha256=a))
(P/'native-inputs.json').write_text(json.dumps(r,indent=2)+'\n')
rows={}
spec=[('2694:2971/2939',1.588,11.846),('2694:2971/2931',1.588,11.846),('9531:9575/9505',.721,3.845)]
d=json.loads(Path('run/focused-geometry.json').read_text())
for name,zl,zs in spec:
 models=d[name]['best_conditional_models']; e=[m['theta_E'] for m in models]
 DL=Planck18.angular_diameter_distance(zl); DS=Planck18.angular_diameter_distance(zs); DLS=Planck18.angular_diameter_distance(zl,zs)
 def a(theta):
  theta=(theta*u.arcsec).to_value(u.rad)
  return float((theta*DL).to_value(u.kpc)),float(((c*c)/(4*G)*DL*DS/DLS*theta**2).to_value(u.Msun))
 rows[name]=dict(photo_z_lens=zl,photo_z_source=zs,radius_mass_limits=[a(min(e)),a(max(e))],columns=['proper kpc','solar mass'])
head=[v for v in f.read_text().splitlines() if v.startswith('#')]
field=[v for v in f.read_text().splitlines() if v.strip() and not v.startswith('#') and v.split()[0] in {'12539','2694','9531'}]
(P/'conditional-mass-scales.json').write_text(json.dumps(dict(assumptions='Planck18, circular equivalent critical scale only, photo-z values used as conditional inputs, not a measured lens mass',scales=rows,FAST_exact_rows=head+field),indent=2)+'\n')
W={x.name:dict(header=fits.getheader(x).tostring(),wcs=WCS(fits.getheader(x)).celestial.to_header().tostring()) for x in sorted(S.glob('*drz_sci.fits'))}
(P/'native-wcs.json').write_text(json.dumps(W,indent=2)+'\n')
