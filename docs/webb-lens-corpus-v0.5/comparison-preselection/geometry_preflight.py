"""Read only pinned FITS headers to compute parent bounds for catalog comparisons."""
import concurrent.futures,json,urllib.request,re,hashlib
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
U='https://irsa.ipac.caltech.edu/data/COSMOS/images/COSMOS-Web_Jan24/NIRCam/v0.8/sci_mosaics/'
bands={'f115w':'30mas','f150w':'30mas','f277w':'60mas','f444w':'60mas'}
def fetch(tile,band):
 fn=f'mosaic_nircam_{band}_COSMOS-Web_{bands[band]}_{tile}_v0_8_sci.fits'
 u=U+fn;q=urllib.request.Request(u,headers={'Range':'bytes=0-23039','Accept-Encoding':'identity'})
 with urllib.request.urlopen(q,timeout=30) as r:
  d=r.read(23040+1);v=r.headers.get('Content-Range','')
  assert r.status==206 and re.fullmatch(r'bytes 0-23039/[0-9]+',v) and len(d)==23040
  et=r.headers.get('ETag');lm=r.headers.get('Last-Modified')
 h=fits.Header.fromstring(d.decode('ascii',errors='replace'),sep='')
 assert h['EXTNAME']=='SCI' and h['NAXIS']==2 and h['BITPIX']==-32
 w=WCS(h).celestial
 n,m=h['NAXIS1'],h['NAXIS2'];x=np.linspace(1,n-2,31);y=np.linspace(1,m-2,31)
 a,b=w.pixel_to_world_values(np.r_[x,x,np.full_like(y,1),np.full_like(y,n-2)],np.r_[np.full_like(x,1),np.full_like(x,m-2),y,y])
 return dict(tile=tile,band=band, url=u,sha256=hashlib.sha256(d).hexdigest(),range=v,etag=et,last_modified=lm,
    bounds_deg=[float(a.min()),float(a.max()),float(b.min()),float(b.max())],
    fits_header=h.tostring(sep='',endcard=True,padding=True))
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:
 f={e.submit(fetch,t,b):(t,b) for t in ('A7','B7','B4') for b in bands}
 result=[]
 for a in concurrent.futures.as_completed(f):
  try:z=a.result();print(z['tile'],z['band'],z['bounds_deg'],flush=True);result.append(z)
  except Exception as ex:print('ERROR',f[a],repr(ex),flush=True)
Path('source-headers.json').write_text(json.dumps(result,indent=2)+'\n')
