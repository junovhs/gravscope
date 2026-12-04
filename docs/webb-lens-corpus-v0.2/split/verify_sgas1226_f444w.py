import hashlib, io, json, numpy as np, subprocess
from astropy.io import fits
from astropy.wcs import WCS
u="https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:JWST/product/jw01355-o003_t012_nircam_clear-f444w_i2d.fits"
r=subprocess.run(['curl','-fsSL','--connect-timeout','8','--max-time','55',u],check=True,capture_output=True)
b=r.stdout
if len(b)!=330995520: raise ValueError(len(b))
with fits.open(io.BytesIO(b),lazy_load_hdus=False) as h:
 h.verify('exception')
 s=h['SCI'];w=h['WHT']; ww=WCS(s.header).celestial
 ra,dec=(186.7137333333,21.8722138889)
 rx,ry=ww.world_to_pixel_values(ra,dec)
 x=int(round(float(rx)));y=int(round(float(ry)))
 radius=150
 sci=s.data[y-radius:y+radius+1,x-radius:x+radius+1]; wt=w.data[y-radius:y+radius+1,x-radius:x+radius+1]
 assert sci.shape==(2*radius+1,)*2 and wt.shape==sci.shape
 valid=np.isfinite(sci)&np.isfinite(wt)&(wt>0)
 result={'product':"jw01355-o003_t012_nircam_clear-f444w_i2d.fits",'url':u,'download_curl_exit':r.returncode,'bytes_read':len(b),'sha256':hashlib.sha256(b).hexdigest(),'native_science_shape_yx':s.shape,'crval_reference_deg':[ra,dec],'center_x_y_native_minus0':[float(rx),float(ry)],'center_x_y_integer':[x,y],'native_roi_shape_yx':sci.shape,'roi_arcsec_approx':np.sqrt(abs(np.linalg.det(ww.pixel_scale_matrix)))*3600*(2*radius+1),'valid_science_positive_weight':int(valid.sum()),'samples':valid.size,'science_bunit':s.header.get('BUNIT'),'filter_primary':h[0].header.get('FILTER'),'cal_ver':h[0].header.get('CAL_VER'),'holdout_ready':False,'caveat':'actual original Stage3 file streamed in memory for single-band coverage only; no model inputs generated or scored; include other bands and definitive source/deflector center before admission'}
 print(json.dumps(result,indent=2),flush=True)
