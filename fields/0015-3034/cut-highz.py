"""Native 0015-3034 stamps, independently ranked pilot; no image segmentation changes."""
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from xml.etree import ElementTree as E
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, time
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astropy.wcs import WCS
import numpy as np
import matplotlib; matplotlib.use('Agg')
from matplotlib import pyplot as plt
base='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
p=Path('0015-3034'); B=('F090W','F115W','F150W','F277W','F356W','F444W'); R=65
C=fits.getdata(next(p.glob('*master.fits')),1); cc=SkyCoord(C['ra'].astype(float),C['dec'].astype(float),unit='deg')
byid={int(r):i for i,r in enumerate(C['id'])}
Z=Table.read(next(p.glob('*zout')),format='ascii.commented_header'); ZI={int(r):i for i,r in enumerate(Z['id'])}
sel=Z[(Z['z_a']>=7)&(Z['l68']>=6.5)]
published=Table.read('highz.ecsv',format='ascii.ecsv')
bands=lambda q: [float(q['f_JWST_NIRCAM_MULTIPLE_'+k]/q['e_JWST_NIRCAM_MULTIPLE_'+k]) if ('e_JWST_NIRCAM_MULTIPLE_'+k in C.names and q['e_JWST_NIRCAM_MULTIPLE_'+k]>0) else None for k in B]
def entry(i):
 z=Z[ZI[int(i)]]; r=C[byid[int(i)]]
 return dict(id=int(i),ra=float(r['ra']),dec=float(r['dec']),z=float(z['z_a']),lo=float(z['l68']),hi=float(z['u68']),snr=bands(r),mag=float(r['MAG_AUTO']))
aux=[]
focus=[3690,3734,7618,2121,3875,5505,5857,12964,7054,4322]
T=focus
partners={}
import csv
for row in csv.DictReader(open('neighbors.tsv'),delimiter='\t'):
 i,j=int(row['center']),int(row['id'])
 if i!=j and float(row['MAG_AUTO'])<28.9 and float(row['radius_arcsec'])<1.99:partners.setdefault(i,[]).append(j)
partners[3690]=[3734,3802,3835]
partners[3734]=[3690,3802,3835]
partners[7618]=[7611,7509,7553]
receipt=dict(nmasters=len(C),n_eazy=len(Z),n_z_a_ge7=int(np.sum(Z['z_a']>=7)),n_l68_ge6p5=int(np.sum(Z['l68']>=6.5)),published_n={f:int(np.sum(published['field_id']=='beacon_'+f)) for f in ('0015-3034',)},bands=B,selection=[dict(entry(i),neighbors=[dict(entry(j),separation=float(cc[byid[i]].separation(cc[byid[j]]).arcsec)) for j in partners.get(i,())]) for i in T])
Path('source-selection.json').write_text(json.dumps(receipt,indent=2))
ks=[k.text for a in ('manifest.xml',) for k in E.parse(a).findall('.//{*}Key')]
def get(url,i,j):
 for attempt in range(3):
  try:
   with urlopen(Request(url,headers={'Range':f'bytes={i}-{j}','Accept-Encoding':'identity'}),timeout=16) as q:
    assert q.status==206 and q.headers['Content-Range'].startswith(f'bytes {i}-{j}/')
    a=q.read(j-i+1); assert len(a)==j-i+1;return a
  except Exception:
   if attempt==2:raise
   time.sleep(1)
def parse(b):
 key=next(k for k in ks if k.endswith('_'+b+'_drz_sci.fits'));url=base+quote(key,safe='/'); f=p/key.rsplit('/',1)[-1]
 if f.exists():
  d=fits.open(f,memmap=True); h=d[0].header; offset=d.fileinfo(0)['datLoc']; plane=d[0].data
 else:
  raw=get(url,0,28799); ix=next((i for i in range(0,len(raw),80) if raw[i:i+8]==b'END     '),None)
  if ix is None:
   raw=get(url,0,57599);ix=next(i for i in range(0,len(raw),80) if raw[i:i+8]==b'END     ')
  offset=((ix+80+2879)//2880)*2880; h=fits.Header.fromstring(raw[:offset].decode());plane=None
 nx,ny=h['NAXIS1'],h['NAXIS2']; assert (h['BITPIX'],h.get('BZERO',0),h.get('BSCALE',1))==(-32,0,1)
 w=WCS(h).celestial
 def grab(i):
  ws=w.world_to_pixel(cc[byid[i]]);x,y=np.rint(ws).astype(int)
  x0,x1=max(0,x-R),min(nx,x+R+1);y0,y1=max(0,y-R),min(ny,y+R+1)
  a=np.full((2*R+1,2*R+1),np.nan,np.float32); start=last=None
  if x1>x0 and y1>y0:
   if plane is None:
    start=int(offset+4*(y0*nx+x0)); last=int(offset+4*((y1-1)*nx+x1)-1); raw=get(url,start,last)
    px=np.ndarray((y1-y0,x1-x0),dtype='>f4',buffer=raw,strides=(4*nx,4))
   else:px=plane[y0:y1,x0:x1]
   a[y0-y+R:y1-y+R,x0-x+R:x1-x+R]=px
  return i,dict(a=a,positions={j:[float(u-x),float(v-y)] for j in (i,*partners.get(i,())) for u,v in [w.world_to_pixel(cc[byid[j]])]},origin=[int(x-R),int(y-R)],sha256=hashlib.sha256(a.astype('>f4').tobytes()).hexdigest(),bytes=[start,last],url=url,finite_fraction=float(np.mean(np.isfinite(a)&(a!=0))))
 if plane is None:
  with ThreadPoolExecutor(max_workers=5) as e:out=dict(e.map(grab,T))
 else:
  out=dict(map(grab,T));d.close()
 return b,out
with ThreadPoolExecutor(max_workers=4) as pool: out=dict(pool.map(parse,B))
for block in range(0,len(T),6):
 t=T[block:block+6]; fig,axs=plt.subplots(len(t),len(B),figsize=(16,2.0*len(t)),layout='constrained',squeeze=False)
 for j,i in enumerate(t):
  for k,b in enumerate(B):
   z=out[b][i]; a=z['a']; m=np.isfinite(a)&(a!=0)
   if m.any():
    sky=np.median(a[m]); noise=max(1e-11,1.4826*np.median(np.abs(a[m]-sky)))
    ax=axs[j,k];ax.imshow(np.arcsinh((a-sky)/(2*noise)),origin='lower',cmap='gray',vmin=-.6,vmax=4.0,extent=[-R-.5,R+.5,-R-.5,R+.5])
   else:ax=axs[j,k]; ax.text(.15,.5,'Out of coverage',transform=ax.transAxes)
   for o,(x,y) in z['positions'].items():
    if max(abs(x),abs(y))>R-6:continue
    ax.scatter(x,y,s=28,marker='+',c='#ffa54c' if o==i else '#a9eaef')
    if k in (0,5):ax.text(x+3,y+5,str(o),color='#ffa54c' if o==i else '#a9eaef',fontsize=7)
   if not j:ax.set_title(b)
   if not k:ax.set_ylabel(f'{i}  z={entry(i)["z"]:.2f}' if i in aux else str(i))
   ax.set(xlim=(-R,R),ylim=(-R,R),xticks=[],yticks=[])
 fig.savefig(f'focused-{block//6+1}.jpg',dpi=130);plt.close(fig)
np.savez_compressed('native-focused.npz',**{f'{i}_{b}':z['a'] for b,g in out.items() for i,z in g.items()})
Path('native-focused-receipt.json').write_text(json.dumps({b:{i:{k:v for k,v in z.items() if k!='a'} for i,z in g.items()} for b,g in out.items()},indent=2))
