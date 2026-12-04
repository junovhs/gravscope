"""Sample published cluster-model maps; never a statement of local lens evidence."""
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates
import numpy as np,json,csv,hashlib
from pathlib import Path
q=list(csv.DictReader(open('anchors.csv')))
ra=np.asarray([float(x['ra_icrs_deg']) for x in q]);dec=np.asarray([float(x['dec_icrs_deg']) for x in q])
data={};details={}
URL='https://archive.stsci.edu/hlsps/canucs/dr1/macs0417/model/'
for name in ('gamma','kappa'):
 p=Path(f'model/hlsp_canucs_jwst-hst_multi_macs0417-{name}-dlsds1-best-300mas_multi_v1_model.fits')
 with fits.open(p) as f:
  im=f[0].data;w=WCS(f[0].header).celestial
  x,y=w.world_to_pixel_values(ra,dec); ok=(x>=1)&(x<im.shape[1]-1)&(y>=1)&(y<im.shape[0]-1)
  values=np.full(len(x),np.nan);values[ok]=map_coordinates(im,[y[ok],x[ok]],order=1)
 data[name]=values
 pg=Path(str(p)+'.gz')
 with pg.open('rb') as h:digest=hashlib.file_digest(h,'sha256').hexdigest()
 finite=values[np.isfinite(values)]
 details[name]={"source_product":URL+pg.name,"archive_sha256":digest,"bytes":pg.stat().st_size,
                "centers_with_finite_value":len(finite),"quantiles_0_50_95_100":np.quantile(finite,[0,.5,.95,1]).tolist() if len(finite) else []}
def candidate(row):return row['secure_paper_rule']=='True' and row['not_catalog_excluded']=='True' and row['unflagged_3_arcsec_aperture_four_bands']=='True'
eligible=np.array([candidate(x) for x in q])
stats=dict(series=details,all_positive_rows=len(q),eligible_prior_subset=int(eligible.sum()),metric_definition="DR1 best-model maps normalized to D_ls/D_s=1. Not individual source magnification.")
for k,v in data.items():
 a=v[eligible&np.isfinite(v)]
 stats[k+"_qualified"]={"n":len(a),"min_median_max":np.quantile(a,[0,.5,1]).tolist() if len(a) else []}
with open('cluster-context.csv','w',newline='') as f:
 z=csv.writer(f);z.writerow(['source','z_spec','gamma_dlsds1','kappa_dlsds1','prior_qualified_anchor'])
 for i,p in enumerate(q):z.writerow([p['source'],p['z_spec'],*(float(data[k][i]) if np.isfinite(data[k][i]) else '' for k in ('gamma','kappa')),bool(eligible[i])])
Path('cluster-context.json').write_text(json.dumps(stats,indent=2)+"\n")
print(json.dumps(stats,indent=2))
