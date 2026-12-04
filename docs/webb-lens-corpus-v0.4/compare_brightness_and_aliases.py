"""Descriptive aperture/same-sky audit; not a ranking and not a lens classifier."""
import argparse, csv, json
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u
from query_irsa import targets
p=argparse.ArgumentParser();p.add_argument('cowls',type=Path);p.add_argument('prior_pack',type=Path);a=p.parse_args()
cat={r['code']:r for r in csv.DictReader(a.cowls.open())}
pack=[json.loads(l) for l in a.prior_pack.read_text().splitlines()];pos=[r for r in pack if r.get('binary_label')==1]
coords=SkyCoord([r['ra_deg'] for r in pos]*u.deg,[r['dec_deg'] for r in pos]*u.deg)
yy,xx=np.mgrid[:96,:96]; rad=np.hypot(xx-47.5,yy-47.5)*.06
out=[]
for k,(n,t,ra,dec) in targets.items():
 q=cat.get(n)
 distances=coords.separation(SkyCoord(ra*u.deg,dec*u.deg)).arcsec
 nearest=int(distances.argmin())
 values={}
 for b in ['f115w','f150w','f277w','f444w']:
  data=np.load('verified/'+k+'-'+b+'-aligned.npy',allow_pickle=False)
  assert data.shape==(96,96)
  ann=data[(rad>=1.6)&(rad<2.2)];ann=ann[np.isfinite(ann)]
  core=data[rad<.36];assert np.isfinite(core).all() and len(ann)>700
  bg=float(np.median(ann));mad=float(np.median(abs(ann-bg))*1.4826)
  values[b]={'core_mean_minus_local_background_MJy_sr':float(np.mean(core)-bg),'annulus_pixel_MAD_sigma_MJy_sr':mad,'annulus_valid_n':int(len(ann))}
 out.append(dict(key=k,id=n,tile=t,cowls_model_row={k:q[k] for k in ['score','ra','dec','einstein_radius','lens_spec_z','F115W_source_magnitude_ab']} if q else None,
  nearest_prior_staged_positive_id=pos[nearest]['image_id'],nearest_prior_staged_positive_arcsec=float(distances[nearest]),diagnostic=values))
print(json.dumps(out,indent=2))
