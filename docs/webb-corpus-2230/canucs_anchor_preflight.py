"""Catalogue provenance/coverage only. No redshift pairing or lens search."""
from pathlib import Path
from astropy.io import fits
from astropy.coordinates import SkyCoord
import astropy.units as u
from collections import Counter
import csv,hashlib,io,json,zipfile
import numpy as np
import pyarrow.parquet as pq

CAT=Path("canucs-preflight/macs0417-ncf-photometry.fits")
PRIMARY_URL="https://www.canfar.net/storage/vault/file/canucs/CANUCS_DR1/catalogs/"+   "hlsp_canucs_jwst-hst_multi_macs0417-ncf_multi_v1_photometry-cat.fits"
BANDS=("F115W","F150W","F277W","F444W")
with fits.open(CAT) as f:d=f[1].data.copy()
z=np.asarray(d['Z_SPEC'],dtype=float)
canon=np.asarray(d['REF_SPECZ'],str)
astrospec=(canon=='SA25')
positive=np.isfinite(z)&(z>0)
secure=positive&(d['Z_Q']==3)&(~astrospec | np.isin(d['Z_Q_REF'],[1,3]))
notmask=~(d['FLAG_EXCLUDE'] | d['FLAG_BCG'] | d['FLAG_HIGH_BCGCONTAMI'])
def flags(bands,num):
 out=np.ones(len(d),dtype=bool)
 for b in bands:
  for k in ('FOV','BPR'):
   vals=np.asarray(d[f'FLAG_{k}_MASTER_{b}'],str)
   out&=np.asarray([len(x)==8 and x[num]=='0' for x in vals])
 return out
with zipfile.ZipFile('handoff.zip') as zz:
 old=pq.ParquetFile(io.BytesIO(zz.read("all_cutouts_df.parquet"))).read(columns=['RA','DEC'],use_threads=False)
a=SkyCoord(old['RA'].to_numpy()*u.deg,old['DEC'].to_numpy()*u.deg)
j=np.flatnonzero(positive)
b=SkyCoord(np.asarray(d['RA'])[j]*u.deg,np.asarray(d['DEC'])[j]*u.deg)
_,distance,_=b.match_to_catalog_sky(a)
flags3=flags(BANDS,7); flags03=flags(BANDS,3)
rows=[]
for k,(i,dist) in enumerate(zip(j,distance.arcsec)):
 rows.append(dict(source=int(d["SOURCE"][i]),ra_icrs_deg=float(d["RA"][i]),dec_icrs_deg=float(d["DEC"][i]),
  z_spec=float(z[i]),redshift_reference=str(canon[i]),z_q=int(d["Z_Q"][i]),
  z_q_ref=int(d["Z_Q_REF"][i]),id_specz=str(d["ID_SPECZ"][i]),secure_paper_rule=bool(secure[i]),
  not_catalog_excluded=bool(notmask[i]),unflagged_0p3_arcsec_aperture_four_bands=bool(flags03[i]),
  unflagged_3_arcsec_aperture_four_bands=bool(flags3[i]),nearest_Dima_center_arcsec=round(float(dist),6)))
with open("canucs-ncf-positive-redshifts.csv","w",newline="") as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
out={"cat_url":PRIMARY_URL,"cat_bytes":CAT.stat().st_size,"cat_sha256":hashlib.sha256(CAT.read_bytes()).hexdigest(),
 "rows":len(d),"positive_zspec":int(positive.sum()),"secure":int(secure.sum()),
 "secure_own_prism":int((secure&astrospec).sum()),"secure_ancillary":int((secure&~astrospec).sum()),
 "redshift_refs":dict(Counter(canon[positive])), "secure_mask_and_0p3_arcsec_aperture_four_bands":int((secure&notmask&flags03).sum()),
 "secure_mask_and_3_arcsec_aperture_four_bands":int((secure&notmask&flags3).sum()),
 "secure_mask_and_3_arcsec_aperture_own_prism":int((secure&astrospec&notmask&flags3).sum()),
 "secure_mask_and_3_arcsec_aperture_ancillary":int((secure&~astrospec&notmask&flags3).sum()),
 "nearest_Dima_center_arcsec":float(distance.arcsec.min()),"Dima_centers_checked":len(old),
 "tested_aperture_flags_not_independent_native_pixel_coverage":True,"lens_models_or_detections_run":False}
Path("canucs-ncf-anchor-receipt.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out,indent=2))
