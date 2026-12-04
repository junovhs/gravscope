"""Verify each locally preserved FITS and native weight array against transport and pixel receipts."""
import hashlib, json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates
from query_irsa import targets
H=lambda d:hashlib.sha256(d).hexdigest()
v=Path('verified')
files=[v/'receipts.json',*v.glob('receipts-*.json')];files=[p for p in files if p.exists()]
rows=sum((json.loads(p.read_text()) for p in sorted(files)),[])
assert len(rows)==len(set((r['key'],r['band']) for r in rows))==32
metrics=dict(pairs=len(rows),science_bytes=0,wht_range_bytes=0,sci_row_transport_bytes=0,max_parent_grid_error_px=0,mask_differences={})
for r in rows:
 k,b=r['key'],r['band']; stem=f'{k}-{b}'
 d=(v/(stem+'-sci.fits')).read_bytes();assert len(d)==r['bytes'] and H(d)==r['sha256']
 metrics['science_bytes']+=len(d);metrics['wht_range_bytes']+=r['wht']['bytes']
 metrics['sci_row_transport_bytes']+=r['exact_parent_sci_center_row']['bytes']
 metrics['max_parent_grid_error_px']=max(metrics['max_parent_grid_error_px'],r['parent_registration_max_px'])
 c=np.load(v/(stem+'-native-wht.npy'),allow_pickle=False);assert list(c.shape)==r['wht_shape_yx'] and H(c.astype('>f4').tobytes())==r['wht_sha256']
 x0,y0=r['wht_starts_xy_in_service_sci']
 with fits.open(v/(stem+'-sci.fits')) as f:
  a=f[0].data.copy(); w=WCS(f[0].header).celestial
 assert list(a.shape)==r['shape_yx']
 cut=a[y0:y0+c.shape[0],x0:x0+c.shape[1]]
 metrics['mask_differences'][stem]=int(np.count_nonzero((np.isfinite(cut)&(cut!=0))!=(np.isfinite(c)&(c>0))))
 _,_,ra,dec=targets[k];g=WCS(naxis=2);g.wcs.crpix=[48.5]*2;g.wcs.crval=[ra,dec];g.wcs.cdelt=[-.06/3600,.06/3600];g.wcs.ctype=['RA---TAN','DEC--TAN']
 yy,xx=np.mgrid[:96,:96];px,py=w.world_to_pixel_values(*g.pixel_to_world_values(xx,yy))
 ix=np.floor(px).astype(int)-x0;iy=np.floor(py).astype(int)-y0
 m=np.isfinite(cut)&np.isfinite(c)&(c>0);ok=m[iy,ix]&m[iy+1,ix]&m[iy,ix+1]&m[iy+1,ix+1]
 assert ok.sum()==r['paired_grid_valid']
 aligned=map_coordinates(a.astype(float),[py,px],order=1,mode='constant',cval=np.nan)
 aligned[~ok]=np.nan
 assert np.array_equal(aligned,np.load(v/(stem+'-aligned.npy'),allow_pickle=False),equal_nan=True)
print(json.dumps(metrics,indent=2))
