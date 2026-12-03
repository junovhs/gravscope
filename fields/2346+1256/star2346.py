import csv,json,hashlib
from pathlib import Path
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
from xml.etree import ElementTree as E
from astropy.coordinates import SkyCoord
from astropy.io import fits
from scipy.ndimage import shift
from scipy.spatial import cKDTree
import numpy as np
from star_crop import native_crop
T=fits.getdata('catalog.fits',1)
r,d=T['ra'].astype(float),T['dec'].astype(float)
t=1.0
center=SkyCoord(356.575744629,12.970267296,unit='deg')
se=center.separation(SkyCoord(r,d,unit='deg')).arcsec
p=np.stack([(r-356.575744629)*3508.5,(d-12.970267296)*3600],axis=1)
kd=cKDTree(p)
K=E.parse('manifest.xml').findall('.//{*}Key')
p1=Path('empirical-psfs');p1.mkdir(exist_ok=True)
bands=('F150W','F277W','F356W')
def star_candidates(b):
 k='JWST_NIRCAM_MULTIPLE_'+b
 F=T['f_'+k];G=T['e_'+k];M=T['MAG_AUTO']
 use=np.where((M>20.2)&(M<24.8)&(F>27*G)&(G>0)&(T['class_star']>.935)&(T['flag_detect']>0))[0]
 v=[]
 for i in sorted(use,key=lambda x:se[x]):
  nei=kd.query_ball_point(p[i],.855)
  if any((j!=i and F[j]>.075*F[i]) for j in nei):continue
  v.append(i)
 return v[:5]
def run(b):
 u='https://beacon-jwst.s3.us-west-1.amazonaws.com/'+quote(next(k.text for k in K if k.text.endswith(b+'_drz_sci.fits')),safe='/+')
 images=[]; ids=[]
 w=49; y,x=np.mgrid[:w,:w]-w//2; R=np.hypot(x,y)
 for i in star_candidates(b):
  try:
   raw,count,box=native_crop(u,r[i],d[i]); h=fits.open(BytesIO(raw)); a=h[0].data.astype(float); n,m=a.shape
   if min(n,m)<w:continue
   u0,v0=n//2,m//2;a=a[u0-24:u0+25,v0-24:v0+25]
   if np.mean(a==0)>.02 or not np.isfinite(a).all():continue
   a-=np.median(a[(R>=18)&(R<=23)]); wt=np.maximum(a,0.)*(R<=4.5)
   if wt.sum()<=0:continue
   dx=(x*wt).sum()/wt.sum();dy=(y*wt).sum()/wt.sum()
   if np.hypot(dx,dy)>2.0:continue
   a=shift(a,(-dy,-dx),order=3,mode='constant'); f=a[R<=7].sum()
   if f<=0.:continue
   images.append(a/f);ids.append([int(T['id'][i]),r[i],d[i],se[i],box,hashlib.sha256(raw).hexdigest()])
  except Exception as e: print(b,T['id'][i],e,flush=True)
  if len(images)>=4:break
 print(b,len(images),[i[0] for i in ids],flush=True)
 if len(images)>=3:
  def save(stamp,s):
   k=np.maximum(np.median(stamp,axis=0),0.)*np.clip((24.-R)/5,0,1); k/=k.sum();fits.writeto(p1/(b+'_psf'+s+'.fits'),k.astype(np.float32),overwrite=True,checksum=True)
  save(images,'');save(images[::2],'_split0');save(images[1::2],'_split1')
 return b,[u,ids]
with ThreadPoolExecutor(max_workers=6) as A: a=dict(A.map(run,bands))
Path('empirical-psfs/inputs.json').write_text(json.dumps(a,indent=2)+'\n')
