import concurrent.futures as cf, json,hashlib,urllib.request,urllib.parse
from pathlib import Path
from io import BytesIO
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
D=json.load(open('crossmatch-eclipse-final.json'))['wide']['matches']
Q=json.load(open('crossmatch-q1.json'))['slice-3990']['matches']
choose={'EUCL-DR1-L014237':('F150W','F356W'),'EUCL-DR1-L004097':('F212N','F480M'),'EUCL-DR1-L009438':('F212N','F480M'),'102044185_NEG531734672278660141':('F140M','F430M')}
def uri(product,cl):
 n=product.split('/')[-1]; p=n[:7]
 f=n[:13] if cl==2 else 'L3/t'
 return 'https://stpubdata.s3.us-east-1.amazonaws.com/'+f'jwst/public/{p}/{f}/{n}'
def get_range(url,l,r):
 rq=urllib.request.Request(url,headers={'Range':f'bytes={l}-{r}','Accept-Encoding':'identity'})
 with urllib.request.urlopen(rq,timeout=18) as z:
  if z.status!=206 or not z.headers.get('Content-Range','').startswith(f'bytes {l}-{r}/'):raise RuntimeError(('range',z.status,z.headers.get('Content-Range')))
  d=z.read(r-l+2)
  if len(d)!=r-l+1:raise RuntimeError(('length',len(d),r-l+1))
 return d
def hh(data,k):
 l=next(i for i in range(k,len(data),80) if data[i:i+8]==b'END     ')
 return fits.Header.fromstring(data[k:l+80].decode()),((l+80+2879)//2880)*2880
def aws(job):
 id,band,ra,dec,row=job
 url=uri(row[2],row[3]);rxy=None
 try:
  b=get_range(url,0,115199); p,o=hh(b,0)
  h,s=hh(b,o)
  if h.get('EXTNAME')!='SCI' or h['NAXIS']!=2 or h['BITPIX']!=-32:raise ValueError('SCI not standard float')
  W=WCS(h).celestial; x,y=np.asarray(W.world_to_pixel_values(ra,dec)); ny,nx=h['NAXIS2'],h['NAXIS1']
  scale=np.sqrt((W.pixel_scale_matrix**2).sum(axis=0))*3600
  R=(5/scale).round().astype(int); i,j=np.asarray([x,y]).round().astype(int)
  xa,xb=max(0,i-R[0]),min(nx,i+R[0]+1); ya,yb=max(0,j-R[1]),min(ny,j+R[1]+1)
  if xa>=xb or ya>=yb:raise ValueError('no SCI pixels at position')
  l=s+4*(ya*nx+xa);r=s+4*((yb-1)*nx+xb)-1
  if r-l+1>10000000:raise ValueError('cutout exceeds remote cap')
  a=get_range(url,l,r)
  D=np.ndarray((yb-ya,xb-xa),dtype='>f4',buffer=a,strides=(nx*4,4)).copy()
  oh=W[ya:yb,xa:xb].to_header(relax=True); oh['BUNIT']=h.get('BUNIT','')
  f=Path('stamps',f'{id}-{band}.fits');fits.writeto(f,D,oh,overwrite=True,checksum=True)
  rect=W.world_to_pixel_values(ra,dec)
  return dict(id=id,band=band,url=url,file=str(f),range=[l,r],bytes=len(a)+len(b),science_fraction=float(np.mean(np.isfinite(D)&(D!=0))),sample_pixel_scale_arcsec=scale.tolist(),observed_center_xy=[x-xa,y-ya],shape=list(D.shape),sha256=hashlib.sha256(f.read_bytes()).hexdigest())
 except Exception as e:return dict(id=id,band=band,url=url,error=repr(e))
def dja(job):
 id,band,ra,dec,_=job
 query=urllib.parse.urlencode(dict(ra=ra,dec=dec,filters=band.lower()+'-clear',size=10,output='fits_weight'))
 url='https://grizli-cutout.herokuapp.com/thumb?'+query
 try:
  with urllib.request.urlopen(url,timeout=21) as r: raw=r.read(3_000_001)
  if len(raw)>3_000_000:raise ValueError('DJA data over 3MB cap')
  im=fits.open(BytesIO(raw)); shapes=[(x.name,x.data.shape if x.data is not None else None) for x in im]
  dst=Path('stamps',f'{id}-{band}-DJA.fits');dst.write_bytes(raw)
  return dict(id=id,band=band,url=url,bytes=len(raw),shapes=shapes)
 except Exception as e:return dict(id=id,band=band,url=url,error=repr(e))
jobs=[]
for v in D+Q:
 r=v['eclipse']; i=r['Unique_Identifier']
 for b in choose.get(i,[]):
  row=sorted(v['obs_list'][b],key=lambda y:(y[1],y[3]),reverse=True)[0]
  jobs.append([i,b,float(r['RA_obj']),float(r['DEC_obj']),row])
Path('stamps').mkdir(exist_ok=True)
with cf.ThreadPoolExecutor(max_workers=8) as E:
 aws_s=list(E.map(aws,jobs))
 for a in aws_s:print(a,flush=True)
 misses={(x['id'],x['band']) for x in aws_s if 'error' in x}
 dja_s=list(E.map(dja,[j for j in jobs if tuple(j[:2]) in misses]))
 for a in dja_s:print(a,flush=True)
Path('stamp-receipts.json').write_text(json.dumps(dict(aws=aws_s,dja=dja_s),indent=2,default=lambda q:q.item())+'\n')
