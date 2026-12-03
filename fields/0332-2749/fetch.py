from xml.etree import ElementTree as E
from urllib.parse import quote
from math import ceil
from io import BytesIO
import concurrent.futures as F
from pathlib import Path
import json,hashlib
from urllib.request import urlopen
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'src'))
from euclid_overlap_pilot import raw_range
BASE='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
TARGETS={'a6608': (53.005013, -27.824554), 'a16743': (53.001728, -27.812489), 'a17529': (53.085506, -27.808601), 'a19513': (53.075996, -27.806505), 'a5025': (53.08633, -27.823927), 'a12382': (53.087475, -27.814884), 'a18718': (53.058949, -27.808054), 'a24726': (53.001209, -27.802843)}
def do(t):
 q,k,kind,ra,dec=t
 url=BASE+quote(k)
 p=Path(q);p.mkdir(exist_ok=True)
 name=k.rsplit('/',1)[-1]
 if kind=='catalog':
  cat=p/name
  if cat.exists():raw=cat.read_bytes()
  else:
   with urlopen(url,timeout=30) as h: raw=h.read(55_000_001)
  if len(raw)>55_000_000:raise RuntimeError('catalog cap exceeded')
  downloaded=len(raw);bbox=None
 else:
  b=raw_range(url,0,28799)
  end=next(i for i in range(0,len(b),80) if b[i:i+8]==b'END     ')
  offset=2880*ceil((end+80)/2880)
  h=fits.Header.fromstring(b[:offset].decode('ascii'))
  assert h['NAXIS']==2
  w=WCS(h).celestial
  x,y=map(float,w.world_to_pixel_values(ra,dec))
  sx,sy=h['NAXIS1'],h['NAXIS2']
  dx,dy=np.sqrt(np.sum(w.pixel_scale_matrix**2,axis=0))*3600
  ax,bx=max(0,round(x-2.9/dx)),min(sx,round(x+2.9/dx))
  ay,by=max(0,round(y-2.9/dy)),min(sy,round(y+2.9/dy))
  assert (bx>ax and by>ay)
  dt=np.dtype({-32:'>f4',-64:'>f8',16:'>i2',32:'>i4'}[h['BITPIX']])
  start=offset+(ay*sx)*dt.itemsize
  stop=offset+(by*sx)*dt.itemsize-1
  if stop-start+1>15_000_000:raise RuntimeError('row strip too large')
  z=np.frombuffer(raw_range(url,start,stop),dtype=dt).reshape(by-ay,sx)[:,ax:bx].copy()
  if 'BSCALE' in h or 'BZERO' in h:z=z.astype(float)*h.get('BSCALE',1)+h.get('BZERO',0)
  c=w[ay:by,ax:bx].to_header(relax=True)
  for s in ('BUNIT','PHOTMJSR','PIXAR_SR','RA_TARG','DEC_TARG','FILTER','INSTRUME','TELESCOP'):
   if s in h:c[s]=h[s]
  mem=BytesIO(); fits.PrimaryHDU(z,c).writeto(mem,checksum=True)
  raw=mem.getvalue(); downloaded=28800+(stop-start+1);bbox=[ax,bx,ay,by]
 (p/name).write_bytes(raw)
 info=dict(path=str(p/name),url=url,downloaded_bytes=downloaded,native_xyxy=bbox,sha256=hashlib.sha256(raw).hexdigest())
 print(info,flush=True);return info
jobs=[]
for q,(ra,dec) in TARGETS.items():
 ks=[v.findtext('{*}Key') for v in E.parse('field.xml').findall('.//{*}Contents')]
 for k in ks:
  if k.endswith(('master.fits','master_eazy.zout','master_eazy_phys.fits')) and q=='a6608':jobs.append((q,k,'catalog',ra,dec))

  for b in (('F090W','F115W','F150W','F200W','F356W','F444W') if q in ('a6608','a16743','a17529','a19513') else ('F115W','F200W','F356W','F444W')):
   if k.endswith('_'+b+'_drz_sci.fits'):
    jobs.append((q,k,'image',ra,dec))
with F.ThreadPoolExecutor(8) as ex:
 o=list(ex.map(do,jobs))
Path('fetch-manifest.json').write_text(json.dumps(o,indent=2)+'\n')
