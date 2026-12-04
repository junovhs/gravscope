"""Catalog consistency checks on two already reviewed external alerts, not a selector."""
import csv,json,numpy as np
from pathlib import Path
from astropy.io import fits
from astropy.coordinates import SkyCoord
import astropy.units as u
p=Path('../gravscope-corpus-2230/canucs-preflight/macs0417-ncf-photometry.fits')
ids=(1206387,1200095)
with fits.open(p) as h:d=h[1].data.copy()
co=SkyCoord(d['RA']*u.deg,d['DEC']*u.deg)
res={}
for i in ids:
 j=np.flatnonzero(d['SOURCE']==i)[0]
 sep=co[j].separation(co).arcsec
 rows=[]
 for k in np.flatnonzero(sep<=1.5):
  r=d[k]; z=float(r['Z_SPEC']); zz=float(r['Z_ML'])
  rows.append(dict(source=int(r['SOURCE']),separation_arcsec=float(sep[k]),spec_z=z if np.isfinite(z) and z>0 else None,
                   photo_z=zz if np.isfinite(zz) and zz>0 else None,
                   photometry_flag_0p3=bool(r['USE_PHOT_APER03'])))
 res[str(i)]=sorted(rows,key=lambda r:r['separation_arcsec'])
Path('review-neighborhoods.json').write_text(json.dumps(res,indent=2)+"\n")
print(json.dumps(res,indent=2))
