"""Native sparse FITS cutouts for published BEACON 2325-1203 sources."""
import csv,hashlib,json,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from xml.etree import ElementTree as E
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astropy.wcs import WCS
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BASE='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
FIELD='beacon_2325-1203'; pair=(1556,1602)
B=('F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W')
C=fits.getdata(next(Path('.').glob('*master.fits')),1)
Z=Table.read(next(Path('.').glob('*zout')),format='ascii.commented_header')
I={int(k):i for i,k in enumerate(C['id'])}; J={int(k):i for i,k in enumerate(Z['id'])}
t=Table.read('published-highz.ecsv',format='ascii.ecsv'); t=t[t['field_id']==FIELD]
published={int(q['object_id'].rsplit('_',1)[-1]):q for q in t}; centers=SkyCoord(C['ra'],C['dec'],unit='deg')
coords={o:SkyCoord(r['R.A.'],r['Decl.'],unit='deg') for o,r in published.items()}
middle=SkyCoord((coords[pair[0]].ra+coords[pair[1]].ra)/2,(coords[pair[0]].dec+coords[pair[1]].dec)/2)
keylist=[n.text for n in E.parse('manifest.xml').findall('.//{*}Key')]
def get(url,i,j):
 for attempt in range(2):
  try:
   q=Request(url,headers={'Range':f'bytes={i}-{j}','Accept-Encoding':'identity'})
   with urlopen(q,timeout=18) as r:
    assert r.status==206 and r.headers['Content-Range'].startswith(f'bytes {i}-{j}/')
    a=r.read(j-i+1); assert len(a)==j-i+1;return a
  except Exception:
   if attempt==1:raise
   time.sleep(1)
def read_header(b):
 k=next(k for k in keylist if k.endswith('_'+b+'_drz_sci.fits')); url=BASE+quote(k,safe='/')
 a=get(url,0,28799); i=next(i for i in range(0,len(a),80) if a[i:i+8]==b'END     ')
 offset=((i+80+2879)//2880)*2880; h=fits.Header.fromstring(a[:offset].decode())
 assert h['BITPIX']==-32 and h.get('BZERO',0)==0 and h.get('BSCALE',1)==1
 return b,(url,offset,int(h['NAXIS1']),int(h['NAXIS2']),WCS(h).celestial)
def properties(i):
 q=C[I[i]];z=Z[J[i]]
 s={}
 for k in B:
  fs,es=[q[j+'_JWST_NIRCAM_MULTIPLE_'+k] for j in ('f','e')]
  s[k]=dict(f=float(fs),e=float(es),sn=float(fs/es) if es>0 else None)
 return dict(id=i,ra=float(q['ra']),dec=float(q['dec']),mag=float(q['MAG_AUTO']),
             star=float(q['class_star']),z={j:float(z[j]) for j in ('z_spec','z_a','l68','u68','odds')},phot=s)
def clean(v):
 if isinstance(v,dict):return {k:clean(w) for k,w in v.items()}
 if isinstance(v,list):return [clean(w) for w in v]
 if isinstance(v,float) and not np.isfinite(v):return None
 return v
source={}
for o,c in {'pair':middle,**coords}.items():
 r=centers.separation(c).arcsec
 if o=='pair':
  ids=sorted(np.flatnonzero((r<=4.7)&((C['MAG_AUTO']<28.6)|np.isin(C['id'],pair))),key=lambda i:r[i])
 else:
  ids=sorted(np.flatnonzero((r<=3.1)&((C['MAG_AUTO']<27.6)|(C['id']==o))),key=lambda i:r[i])
 source[str(o)]=dict(center=[float(c.ra.deg),float(c.dec.deg)],neighbors=[dict(properties(int(C['id'][i])),separation=float(r[i])) for i in ids])
Path('neighbors.json').write_text(json.dumps(clean(source),indent=2,allow_nan=False))
with ThreadPoolExecutor(5) as p:H=dict(p.map(read_header,B))
plan=[]
def planned(t,b,R):
 c=middle if t=='pair' else coords[t]
 url,off,nx,ny,w=H[b]
 x,y=map(int,np.rint(w.world_to_pixel(c)))
 x0,x1=max(0,x-R),min(nx,x+R+1); y0,y1=max(0,y-R),min(ny,y+R+1)
 assert x0<x1 and y0<y1
 start=off+4*(y0*nx+x0); stop=off+4*((y1-1)*nx+x1)-1
 return (t,b,R,x,y,x0,x1,y0,y1,start,stop)
def total(p):
 return sum(s[-1]-s[-2]+1 for s in p)+sum(q['size'] for q in json.load(open('catalog-receipt.json')))+8*28800
for b in B:plan.append(planned('pair',b,135))
singles=[o for o in published if o not in pair]
primary=('F150W','F200W','F356W','F444W')
for o in singles:
 for b in primary:plan.append(planned(o,b,54))
assert total(plan)<120_000_000,total(plan)
for b in ('F115W','F277W','F090W','F410M'):
 for o in singles:
  q=planned(o,b,54)
  if total(plan+[q])<116_000_000:plan.append(q)
print('planned bytes',total(plan), 'jobs',len(plan),flush=True)
def grab(q):
 t,b,R,x,y,x0,x1,y0,y1,start,stop=q
 url,off,nx,ny,w=H[b]
 a=np.full((2*R+1,2*R+1),np.nan,np.float32)
 raw=get(url,start,stop)
 v=np.ndarray((y1-y0,x1-x0),dtype='>f4',buffer=raw,strides=(4*nx,4))
 a[y0-y+R:y1-y+R,x0-x+R:x1-x+R]=v
 z=source[str(t)]['neighbors']; pos=SkyCoord([k['ra'] for k in z],[k['dec'] for k in z],unit='deg')
 u,l=w.world_to_pixel(pos)
 return (t,b),dict(a=a, center_xy=[x,y], radius_pix=R,sha256=hashlib.sha256(a.astype('>f4').tobytes()).hexdigest(),
                  byte_range=[start,stop],url=url,valid_frac=float(np.mean((a!=0)&np.isfinite(a))),
                  marks={k['id']:[float(f-x),float(g-y)] for k,f,g in zip(z,u,l)})
with ThreadPoolExecutor(7) as e:results=dict(e.map(grab,plan))
def plot(ts,bands,name,annotated=True,size=(16,6)):
 fig,axarr=plt.subplots(len(ts),len(bands),figsize=size,layout='constrained',squeeze=False)
 for n,t in enumerate(ts):
  src=source[str(t)]
  for j,b in enumerate(bands):
   ax=axarr[n,j];ax.set(xticks=[],yticks=[])
   if n==0:ax.set_title(b)
   if not j:ax.set_ylabel(str(t))
   z=results.get((t,b))
   if z is None: ax.text(.10,.55,'Not retrieved',transform=ax.transAxes); continue
   R=z['radius_pix']; a=z['a']; good=np.isfinite(a)&(a!=0)
   if not good.any():continue
   o=np.median(a[good]); s=max(1e-10,1.4826*np.median(abs(a[good]-o)))
   ax.imshow(np.arcsinh((a-o)/(2*s)),origin='lower',cmap='gray',vmin=-.6,vmax=3.85,extent=[-R-.5,R+.5,-R-.5,R+.5])
   for k,(x,y) in z['marks'].items():
    if max(abs(x),abs(y))>R-5:continue
    row=next(q for q in src['neighbors'] if q['id']==k)
    hi=k in pair or k==t; other=annotated and (row['mag']<25.8 or (t=='pair' and b in ('F150W','F444W')))
    if hi or other:
     ax.plot(x,y,'+',color='#ffa340' if hi else '#a9f2ff',markersize=7 if hi else 4)
     if hi or j==len(bands)-1:ax.text(x+2,y+4,str(k),color='#ffa340' if hi else '#a9f2ff',fontsize=6)
   ax.set(xlim=(-R,R),ylim=(-R,R))
 fig.savefig(name,dpi=142);plt.close(fig)
plot(['pair'],B,'primary-pair.jpg',size=(19,3.4))
plot(['pair'],('F150W','F200W','F356W','F444W'),'primary-pair-large.jpg',size=(16,4.4))
plot(singles[:4],('F115W',*primary),'published-neighbors-1.jpg',size=(10,8))
plot(singles[4:],('F115W',*primary),'published-neighbors-2.jpg',size=(10,6))
np.savez_compressed('native.npz',**{f'{t}_{b}':o['a'] for (t,b),o in results.items()})
Path('native-receipt.json').write_text(json.dumps({f'{t}_{b}':{k:v for k,v in o.items() if k!='a'} for (t,b),o in results.items()},indent=2))
print('verified',len(results),'native stamps; bytes',total(plan),flush=True)
