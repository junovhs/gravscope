#!/usr/bin/env python3
import csv,json,hashlib,math
from itertools import product
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
import numpy as np
from astropy.wcs import WCS
from astropy.io import fits
from astropy.wcs.utils import proj_plane_pixel_scales
S3="https://stpubdata.s3.amazonaws.com"
A={r['id']:r for r in csv.DictReader(open('in/anchors.csv'))}
def get(url,start,end):
 req=Request(url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
 with urlopen(req,timeout=22) as f:
  if f.status!=206 or not f.headers.get('Content-Range','').startswith(f'bytes {start}-{end}/'):raise ValueError('unverified HTTP byte range')
  blob=f.read(end-start+2)
  if len(blob)!=end-start+1:raise ValueError('size mismatch')
  return blob
def hdr(raw,off=0):
 end=next(i for i in range(off,len(raw),80) if raw[i:i+8]==b'END     ')
 end=math.ceil((end+80)/2880)*2880
 return fits.Header.fromstring(raw[off:end].decode('ascii')),end
def data_size(h):
 count=int(np.prod([int(h[f'NAXIS{i}']) for i in range(1,int(h['NAXIS'])+1)])) if h['NAXIS'] else 0
 return math.ceil((count*abs(h['BITPIX'])//8+h.get('PCOUNT',0))/2880)*2880
def extract(job):
 aid,stem,b=job
 puid=stem.split('-')[0];obs=stem.split('-')[1].split('_')[0]
 url=f'{S3}/jwst/public/{puid}/L3/t/{obs}/{stem}_nircam_clear-{b}_i2d.fits'
 a=A[aid]; d=dict(anchor=aid,filter=b,archive=url)
 try:
  raw=get(url,0,86399)
  ph,idx=hdr(raw,0); sh,dat=hdr(raw,idx)
  assert ph['NAXIS']==0 and sh['EXTNAME']=='SCI' and sh['BITPIX']==-32 and sh['NAXIS']==2
  sky=WCS(sh).celestial
  sc=float(np.mean(proj_plane_pixel_scales(sky))*3600)
  x,y=map(float,sky.world_to_pixel_values(float(a['ra']),float(a['dec'])))
  nx,ny=sh['NAXIS1'],sh['NAXIS2']; hp=int(np.ceil((4.35 if b=="f200w" else 5.5)/sc))
  if not (hp<=x<nx-hp and hp<=y<ny-hp):return dict(d,error='requested sky or full strip outside SCI array',xy=[x,y],shape=[ny,nx])
  x0,x1,y0,y1=int(x)-hp,int(x)+hp+1,int(y)-hp,int(y)+hp+1
  def section(dat):
   t1,t2=dat+4*nx*y0,dat+4*nx*y1-1
   if t2-t1>34_000_000:raise ValueError('bounded stripe exceeds limit')
   buf=get(url,t1,t2)
   return np.frombuffer(buf,'>f4').reshape(y1-y0,nx)[:,x0:x1].copy(),[t1,t2]
  hdat=dat; mh=sh
  seek=[]
  for i in range(7):
   hnext=hdat+data_size(mh)
   hraw=get(url,hnext,hnext+5759)
   mh,hi=hdr(hraw)
   hdat=hnext+hi
   seek.append([mh['EXTNAME'],hnext,hi])
   if mh['EXTNAME']=='WHT':break
  assert mh['EXTNAME']=='WHT' and mh['BITPIX']==-32
  assert (mh['NAXIS1'],mh['NAXIS2'])==(nx,ny)
  im,sr=section(dat);w,wr=section(hdat)
  mask=np.isfinite(im)&np.isfinite(w)&(w>0)
  yy,xx=np.indices(mask.shape)
  inner=(abs(xx-(x-x0))<=2.6/sc)&(abs(yy-(y-y0))<=2.6/sc)
  h0=sky[y0:y1,x0:x1].to_header(relax=True)
  h0['BUNIT']=sh.get('BUNIT','')
  h0['FILTER']=b.upper()
  h0['SRCSTEM']=stem
  file=Path('in')/f'{aid}-MAST-{b}.fits'
  fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(im,h0,name='SCI'),fits.ImageHDU(w,h0,name='WHT')]).writeto(file,overwrite=True,checksum=True)
  d.update(valid=float(mask.mean()),central_5p2_square_coverage=float(mask[inner].mean()),scale=sc,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),coverage_at_anchor=bool(mask[int(round(y))-y0,int(round(x))-x0]),file=file.name,version=ph.get('CAL_VER'),crds=ph.get('CRDS_CTX'),bounds=[x0,x1,y0,y1],ranges=[sr,wr],extensions=seek)
 except Exception as exc:d['error']=str(exc)
 return d
if __name__=='__main__':
 jobs=[('UDS-70629','jw01837-o001_t001',b) for b in ('f090w','f150w','f200w','f277w','f356w','f444w')]
 with ThreadPoolExecutor(6) as ex:
  rows=list(ex.map(extract,jobs))
 Path('out/mast-native-receipts.json').write_text(json.dumps(rows,indent=2)+'\n')
 for r in rows:print(r,flush=True)
