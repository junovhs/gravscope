import concurrent.futures as cf, hashlib, json, csv, warnings
from xml.etree import ElementTree as E
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from urllib.parse import quote
from pilot_local import raw_range
warnings.simplefilter('ignore',FITSFixedWarning)
ra,dec=149.831385,1.980043
BANDS=('F090W','F150W','F277W','F356W','F444W')
tap=Path('sample.json')
srcs=[]
for x in json.load(open('/tmp/lens/euclid/s3-run/archive-verification.json')):
 if x['target']=='BEACON-0959+0200':
  srcs+=[('Euclid-'+y['band']+'-'+y['type'],y['url']) for y in x['cutouts'] if y['band'] in ['VIS','H'] and y['type'] in ('science','rms') and x['tile']=='101542816']
for k in E.parse('/tmp/lens/agent-euclid-next/beaconkeys.xml').findall('.//{*}Key'):
 for b in BANDS:
  for kind in ('sci','rms'):
   if k.text.endswith(b+'_drz_'+kind+'.fits'):
    srcs.append((b+'-'+kind,'https://beacon-jwst.s3.us-west-1.amazonaws.com/'+quote(k.text,safe='/+')))
Path('patches').mkdir(exist_ok=True)
def get(job):
 tag,url=job
 p=Path('patches',tag+'.fits')
 try:
  h=raw_range(url,0,28799)
  end=next(i for i in range(0,len(h),80) if h[i:i+8]==b'END     ')
  off=2880*((end+80+2879)//2880)
  head=fits.Header.fromstring(h[:off].decode('ascii'))
  if head['NAXIS']!=2 or head.get('PCOUNT',0)!=0 or head.get('BSCALE',1)!=1 or head.get('BZERO',0)!=0:raise ValueError('unexpected FITS')
  w=WCS(head).celestial
  N=80
  theta=np.linspace(0,2*np.pi,N); R=34
  x,y=w.world_to_pixel_values(ra+(R*np.cos(theta)+.2)/(3600*np.cos(np.radians(dec))),dec+(R*np.sin(theta)+.2)/3600)
  xa,xb=max(0,round(x.min())),min(head['NAXIS1'],round(x.max())+1);ya,yb=max(0,round(y.min())),min(head['NAXIS2'],round(y.max())+1)
  if not (xa<xb and ya<yb):raise ValueError('cone not covered '+str((xa,xb,ya,yb)))
  dt=np.dtype({-32:'>f4',-64:'>f8'}[head['BITPIX']]); n=head['NAXIS1']
  l=off+dt.itemsize*(ya*n+xa);r=off+dt.itemsize*((yb-1)*n+xb)-1
  if r-l+1>40_000_000:raise ValueError(f'{r-l+1} exceeds 40 MB')
  req=[(i,min(i+6_999_999,r)) for i in range(l,r+1,7_000_000)]
  raw=b''.join(raw_range(url,lo,hi) for lo,hi in req)
  a=np.ndarray((yb-ya,xb-xa),dtype=dt,buffer=raw,strides=(n*dt.itemsize,dt.itemsize))
  hdr=w[ya:yb,xa:xb].to_header(relax=True);hdr['BUNIT']=head.get('BUNIT',''); fits.writeto(p,a,hdr,checksum=True,overwrite=True)
  result=dict(tag=tag,url=url,path=str(p),ranges=[[0,28799],*req],native_bounds=[xa,xb,ya,yb],native_shape=list(a.shape),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),sample_scale=(np.sqrt((w.pixel_scale_matrix**2).sum(axis=0))*3600).tolist(),bunit=head.get('BUNIT'),success=True)
 except Exception as e:result=dict(tag=tag,url=url,success=False,error=repr(e))
 print(result,flush=True);return result
with cf.ThreadPoolExecutor(max_workers=3) as e: ans=list(e.map(get,[(t,u) for t,u in srcs if not Path('patches',t+'.fits').exists()]))
Path('patch-retry-receipts.json').write_text(json.dumps(ans,indent=2)+'\n')
