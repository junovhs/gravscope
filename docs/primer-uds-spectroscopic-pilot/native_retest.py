from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
import imaging
def native_load(a):
 ret={}
 for p in sorted(Path('in').glob(f"{a['id']}-MAST-*.fits")):
  with fits.open(p,memmap=False) as f:
   i=f['SCI'].data.copy();w=f['WHT'].data.copy();sky=WCS(f['SCI'].header).celestial
   sc=float(np.mean(proj_plane_pixel_scales(sky))*3600)
   b=f['SCI'].header['FILTER']
   ret[b]=(i,w,sky,np.isfinite(i)&np.isfinite(w)&(w>0),{'scale_arcsec':sc})
 return ret
imaging.load=native_load
imaging.J=[x for x in imaging.J if x['anchor']=='UDS-70629']
source=Path('countercheck.py').read_text()
source=source.replace("if q['sep']>3 or q['anchor']=='DIMA-49028':continue","if q['anchor']!='UDS-70629' or q['srcid']!='39987':continue")
source=source.replace("sig=max(float(st[1]),sig) if sig and np.isfinite(sig) else None","sig=sig if sig and np.isfinite(sig) else None")
source=source.replace("out/sis-counterimage-screen.json","out/native-sis-counterimage-screen.json")
exec(compile(source,'native_countercheck','exec'))
