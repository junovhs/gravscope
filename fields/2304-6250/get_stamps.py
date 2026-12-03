import json,hashlib,concurrent.futures as cf,ast,re
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import quote
from xml.etree import ElementTree as E
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
targets={25548:(345.971710,-62.829235,96),22812:(345.940277,-62.829922,62),31801:(345.996063,-62.816113,62)}
keys={k.text.split('_')[-3]:k.text for k in E.parse('manifest.xml').findall('.//{*}Key') if k.text.endswith('_drz_sci.fits') and '_MULTIPLE_' in k.text}
things={25548:['F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W'],
22812:['F115W','F277W','F444W'],31801:['F115W','F277W','F444W']}
def rng(u,l,r):
 req=Request(u,headers={'Range':f'bytes={l}-{r}','Accept-Encoding':'identity'})
 with urlopen(req,timeout=37) as q:
  rg=q.headers.get('Content-Range','')
  if q.status!=206 or not rg.startswith(f'bytes {l}-{r}/'):raise Exception(('range not honored',q.status,rg))
  raw=q.read(r-l+2)
  if len(raw)!=r-l+1:raise Exception(('incorrect response size',len(raw),r-l+1))
 return raw
def cut(entry):
 i,b=entry;ra,dec,R=targets[i]; url='https://beacon-jwst.s3.us-west-1.amazonaws.com/'+quote(keys[b],safe='/')
 try:
  hh=rng(url,0,28799); end=next((i for i in range(0,len(hh),80) if hh[i:i+8]==b'END     '),None)
  if end is None:
   hh=rng(url,0,57599);end=next(i for i in range(0,len(hh),80) if hh[i:i+8]==b'END     ')
  off=((end+80+2879)//2880)*2880
  h=fits.Header.fromstring(hh[:off].decode()); w=WCS(h).celestial; x,y=np.round(w.world_to_pixel_values(ra,dec)).astype(int)
  N,X=h['NAXIS1'],h['NAXIS2']; dt=np.dtype({-32:'>f4',-64:'>f8',16:'>i2',32:'>i4'}[h['BITPIX']]); sz=dt.itemsize
  a,f,c,d=max(0,x-R),min(N,x+R+1),max(0,y-R),min(X,y+R+1)
  l=off+(c*N+a)*sz;r=off+((d-1)*N+f)*sz-1
  if r-l+1>8000000: raise Exception('per-strip cap')
  raw=rng(url,l,r)
  z=np.ndarray((d-c,f-a),dtype=dt,buffer=raw,strides=(sz*N,sz)).copy()
  if h.get('BSCALE',1)!=1 or h.get('BZERO',0)!=0:z=z.astype(float)*h.get('BSCALE',1)+h.get('BZERO',0)
  hdr=w[c:d,a:f].to_header(relax=True)
  for k in ('BUNIT','INSTRUME','TELESCOP','FILTER'):
   if k in h:hdr[k]=h[k]
  out=Path('stamps',f'{i}-{b}.fits');out.parent.mkdir(parents=True,exist_ok=True)
  fits.writeto(out,z,hdr,overwrite=True,checksum=True)
  rec=dict(id=i,band=b,url=url,range_start=l,range_end=r,total_HTTP_bytes=len(raw)+len(hh),bbox_xy=[a,f,c,d],finite_nonzero=float((np.isfinite(z)&(z!=0)).mean()),sha256=hashlib.sha256(out.read_bytes()).hexdigest())
 except Exception as ex: rec=dict(id=i,band=b,url=url,error=repr(ex))
 print(rec,flush=True)
 return rec
if __name__=='__main__':
 entries=[(i,b) for i,v in things.items() for b in v]
 prior=[]
 if Path('fetch.log').exists():
  for ln in Path('fetch.log').read_text().splitlines():
   if ln.startswith('{') and 'sha256' in ln:prior.append(ast.literal_eval(re.sub(r'np.int64\((\d+)\)',r'\1',ln)))
 complete={(r['id'],r['band']) for r in prior}
 with cf.ThreadPoolExecutor(max_workers=6) as e: a=prior+list(e.map(cut,[i for i in entries if i not in complete]))
 Path('stamp-provenance.json').write_text(json.dumps(a,indent=2,default=int)+'\n')
 print(sum(x.get('total_HTTP_bytes',0) for x in a),flush=True)
