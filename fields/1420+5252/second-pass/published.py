"""Bounded source-first audit of four published BEACON +5252 directions."""
from pathlib import Path
import json,csv,warnings
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import numpy as np
from PIL import Image,ImageDraw
from second_pass import BANDS,stretch_gray
from urllib.parse import urlencode
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings('ignore')
P=Path('field');OUT=Path('run'); c=fits.getdata(next(P.glob('*master.fits')),1)
pos=SkyCoord(c['ra'].astype(float),c['dec'].astype(float),unit='deg')
ix={int(t):i for i,t in enumerate(c['id'])}
rawpub={}
with Path('/tmp/lens/highz.ecsv').open() as f:
 for line in f:
  cols=line.split()
  if cols and cols[0]=='beacon_1420+5252':
   rawpub[int(cols[1].rsplit('_',1)[1])]=(float(cols[3]),float(cols[4]),float(cols[8]),line.strip())
zdict={int(r[0]):r[[2,9,10]].tolist() for r in np.loadtxt(next(P.glob('*zout')))}
centers=[7298,2768,11933,10296]
bands=BANDS; files=[fits.open(next(P.glob(f'*{b}_drz_sci.fits')),memmap=True) for b in bands]
fig=Image.new('RGB',(6*150,len(centers)*183),(17,20,22));draw=ImageDraw.Draw(fig)
rows=[]; cut={}
for j,id in enumerate(centers):
 ra,dec,z,row=rawpub[id]; central=SkyCoord(ra,dec,unit='deg')
 sep=central.separation(pos).arcsec
 good=np.where((sep<5.5)&(c['MAG_AUTO']<28.5))[0]
 near=[]
 for i in good:
  co=int(c['id'][i]); mm=round(float(c['MAG_AUTO'][i]),4)
  if co==id:continue
  cols=('F150W','F277W','F356W','F444W')
  profile=[[float(c[f'{k}_JWST_NIRCAM_MULTIPLE_{b}'][i]) for k in ('f','e')] for b in cols]
  near.append(dict(id=co,dist_arcsec=float(sep[i]),mag=mm,zphot68=zdict.get(co),catalog_f150_277_356_444=profile))
 near.sort(key=lambda a:a['dist_arcsec'])
 q=dict(id=id,ra=ra,dec=dec,published_zphot=z,published_zspec=7.176 if id==7298 else None,
        baseline_published_row=row,neighbor_apertures=near,coverage={})
 rows.append(q)
 for k,(b,h) in enumerate(zip(bands,files)):
  w=WCS(h[0].header).celestial;x,y=map(float,w.world_to_pixel(central));cx,cy=round(x),round(y);n=76
  x0=max(0,cx-n); x1=min(h[0].data.shape[1],cx+n+1);y0=max(0,cy-n);y1=min(h[0].data.shape[0],cy+n+1)
  a=np.full((2*n+1,2*n+1),np.nan,dtype='float32')
  if x0<x1 and y0<y1:a[y0-cy+n:y1-cy+n,x0-cx+n:x1-cx+n]=h[0].data[y0:y1,x0:x1]
  cut[f'{id}_{b}_native']=a
  ox=k*150;oy=j*183
  valid=np.isfinite(a)&(a!=0)
  frac=float(valid.mean());q['coverage'][b]=frac
  if valid.sum()>15:
   fig.paste(Image.fromarray(stretch_gray(a)[::-1]).resize((149,149)),(ox,oy+15))
  draw.text((ox+4,oy+1),b,fill='white')
  draw.text((ox+4,oy+165),f'{id} {z:.2f} {frac:.2%}',fill='white')
  if k not in (2,4):continue
  dx,dy=w.world_to_pixel(pos[good]); center=(x-cx+n,y-cy+n)
  for i,xx,yy in zip(good,dx,dy):
   co=int(c['id'][i]);u=ox+float(xx-cx+n)*149/(2*n+1);v=oy+15+149-float(yy-cy+n)*149/(2*n+1)
   if not (ox+4<u<ox+145 and oy+19<v<oy+160):continue
   color='cyan' if co==id else '#ffdf90'
   draw.ellipse((u-3,v-3,u+3,v+3),outline=color)
   draw.text((u+3,v-5),str(co),fill=color)
fig.save(OUT/'published-centers.jpg',quality=88,optimize=True)
np.savez_compressed(OUT/'published-originals.npz',**cut)
(OUT/'published-centers.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
def check(v):
 ra,dec=v['ra'],v['dec']
 u='https://grizli-cutout.herokuapp.com/nirspec_extractions?'+urlencode({'coords':f'{ra:.8f},{dec:.8f}','size':8,'output':'csv'})
 try:
  with urlopen(u,timeout=15) as r:t=r.read(1000001).decode()
  assert len(t)<=1000000
  if not t.startswith(('Nothing found for','root,file,')):raise ValueError('Unrecognized DAWN response')
  (OUT/f"published-{v['id']}-spectra.txt").write_text(t)
  return dict(id=v['id'],url=u,n=0 if t.startswith('Nothing') else len(list(csv.DictReader(t.splitlines()))))
 except Exception as ex:return dict(id=v['id'],url=u,error=str(ex))
with ThreadPoolExecutor(4) as e:r=list(e.map(check,rows))
(OUT/'published-spectra.json').write_text(json.dumps(r,indent=2)+'\n')
print(r)
