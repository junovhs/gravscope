from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as E
from urllib.parse import quote
from urllib.request import Request,urlopen
from hashlib import sha256
import json,time
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
BASE='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
def keys(p):
 return {r.findtext('{*}Key').rsplit('/',1)[-1]:r.findtext('{*}Key') for r in E.parse(p).findall('.//{*}Contents')}
def url(listing,field,b,kind):
 return BASE+quote(keys(listing)[f'beacon_{field}_JWST_NIRCAM_MULTIPLE_{b}_drz_{kind}.fits'])
def fetch(u,l,h):
 for i in range(3):
  try:
   with urlopen(Request(u,headers={'Range':f'bytes={l}-{h}','Accept-Encoding':'identity'}),timeout=30) as r:
    header = r.headers.get('Content-Range','')
    if r.status!=206 or not header.startswith(f'bytes {l}-{h}/'): raise ValueError(f'Unexpected HTTP response: {r.status} {header}')
    s=r.read(h-l+2)
    if len(s)!=h-l+1: raise ValueError('Range length mismatch')
    return s
  except Exception:
   if i==2: raise
   time.sleep(i+0.25)
def meta(u):
 s=fetch(u,0,28799)
 k=next(i for i in range(0,len(s),80) if s[i:i+8]==b'END     ')
 off=2880*((k+80+2879)//2880); h=fits.Header.fromstring(s[:off].decode('ascii'))
 assert h['NAXIS']==2 and h['BITPIX']==-32
 return h,off,dict(url=u,header_range=[0,28799],header_sha256=sha256(s).hexdigest())
def load(u, y0, y1, workers=6, pre=None):
 h,off,rec=meta(u) if pre is None else pre
 nx,ny=h['NAXIS1'],h['NAXIS2']; assert 0<=y0<y1<=ny
 a=np.empty((y1-y0,nx),np.float32)
 def block(yy):
  end=min(y1,yy+256)
  l=off+yy*nx*4; r=off+end*nx*4-1; s=fetch(u,l,r)
  a[yy-y0:end-y0]=np.frombuffer(s,dtype='>f4').reshape(end-yy,nx)
  return dict(y=[yy,end],range=[l,r],sha256=sha256(s).hexdigest())
 with ThreadPoolExecutor(workers) as e: blocks=list(e.map(block,range(y0,y1,256)))
 rec.update(y0=y0,y1=y1,nx=nx,ny=ny,blocks=blocks,native_bytes=28800+sum(v['range'][1]-v['range'][0]+1 for v in blocks))
 print('ready',u,a.shape, rec['native_bytes'],flush=True)
 return a,WCS(h).celestial[y0:y1,0:nx],rec
