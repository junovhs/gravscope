"""Diagnose two already selected sources using public PSF-matched aperture photometry."""
from astropy.io import fits
from astropy.coordinates import SkyCoord,SkyOffsetFrame
import astropy.units as u
import numpy as np,json,csv,hashlib
from pathlib import Path
from scipy.optimize import minimize_scalar
import math

F=Path('../gravscope-corpus-2230/canucs-preflight/macs0417-ncf-photometry.fits')
ids=[1206387,1211711,1206364,1206378]
continuum=["F115W","F140M","F150W","F162M","F182M","F210M","F250M","F277W","F360M","F410M"]
with fits.open(F,checksum=True) as a:
 names=a[1].columns.names
 q=[a[1].data[a[1].data["SOURCE"]==x][0] for x in ids]
 bands=[v.removeprefix("FLUX_APER03_") for v in names if v.startswith("FLUX_APER03_")]
rows=[]
for i,r in zip(ids,q):
 for b in bands:
  rows.append(dict(source=i,band=b,flux_njy=float(r["FLUX_APER03_"+b]),err_njy=float(r["FLUXERR_APER03_"+b]),
                   flag_fov=str(r["FLAG_FOV_MASTER_"+b]),flag_bad=str(r["FLAG_BPR_MASTER_"+b])))
with open("aperture-photometry.csv","w",newline="") as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def pair(a,b,bands):
 a,b=[{r['band']:r for r in rows if r['source']==i} for i in (a,b)]
 def ok(r):return np.isfinite(r['flux_njy']) and np.isfinite(r['err_njy']) and r['err_njy']>0 and r['flag_fov'][3]=='0' and r['flag_bad'][3]=='0'
 keep=[j for j in bands if ok(a[j]) and ok(b[j])]
 x,dx,y,dy=[np.asarray([d[t][key] for t in keep]) for d,key in ((a,'flux_njy'),(a,'err_njy'),(b,'flux_njy'),(b,'err_njy'))]
 loss=lambda s:float(np.sum((y-s*x)**2/(dy**2+s**2*dx**2)))
 k=minimize_scalar(loss,bounds=(0,30),method='bounded').x
 t="F335M"; rr=(b[t]['flux_njy']-k*a[t]['flux_njy'])/math.hypot(b[t]['err_njy'],k*a[t]['err_njy'])
 by={}
 for t in ('F115W','F150W','F277W','F335M','F360M','F444W'):
  z0=a[t]['flux_njy'];z1=b[t]['flux_njy'];err0=a[t]['err_njy'];err1=b[t]['err_njy']
  by[t]={"ratio_second_over_first":z1/z0,"formal_diagonal_ratio_sigma":math.hypot(err1/z0,z1*err0/z0**2)}
 return dict(bands=keep,n=len(keep),fit_flux_scale=k,descriptive_chi2=loss(k),nominal_dof=len(keep)-1,
             held_F335M_flux_second_njy=b["F335M"]['flux_njy'],held_F335M_flux_second_predicted_njy=k*a["F335M"]['flux_njy'],
             held_F335M_diagonal_pull_fixed_scale=rr,band_ratios=by,
             caution="Unknown covariances, background, aperture and source-color gradients; descriptive only. The held-out pull fixes the continuum scale and is not a calibrated significance.")
v=SkyCoord([r['RA'] for r in q]*u.deg,[r['DEC'] for r in q]*u.deg)
local=v.transform_to(SkyOffsetFrame(origin=v[0])); xy=np.stack([local.lon.wrap_at(180*u.deg).arcsec,local.lat.arcsec],axis=1)
d=xy[1]-xy[0];mid=0.5*d;sep=float(np.linalg.norm(d))
geom={}
for i,b in enumerate(ids[2:],2):
 y=xy[i];geom[str(b)]={"tangent_east_north_arcsec":y.tolist(),"to_midpoint_arcsec":float(np.linalg.norm(y-mid)),
  "fraction_along_pair_axis":float(np.dot(y,d)/np.dot(d,d)),
  "perpendicular_to_pair_axis_arcsec":float(abs(np.linalg.det(np.stack([y,d])))/sep),
  "to_pair_A_arcsec":float(np.linalg.norm(y)),"to_pair_B_arcsec":float(np.linalg.norm(y-d))}
out={"catalog_sha256":hashlib.sha256(F.read_bytes()).hexdigest(),"pair_separation_arcsec":sep,
     "continuum_pair_test":pair(ids[0],ids[1],continuum),"simple_geometric_diagnostic":geom,
     "reference_midpoint_tangent_arcsec":mid.tolist(),
     "single_lens_scope":"A plausible simple double needs a deflector between the two images, near the pair axis; this does not exclude more complex mass or an undetected deflector."}
Path("photometry_geometry_receipt.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out,indent=2))
