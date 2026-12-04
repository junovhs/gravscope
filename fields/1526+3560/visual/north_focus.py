import sys,os,io,base64,json,time,subprocess,hashlib,concurrent.futures,warnings
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.table import Table
from PIL import Image,ImageDraw
warnings.filterwarnings('ignore')
out=Path('north-visual')
folder=Path('1526+3560')
shared=Path('1526+3560')
B=('F090W','F115W','F150W','F277W','F356W','F444W')
ids=(12855,16607,7691,9072,3335,18253,13375,20807,18791,14099)
h=72
C=fits.getdata(next(folder.glob('*master.fits')),1)
Z=Table.read(next(folder.glob('*zout')),format='ascii.commented_header')
CI={int(j):i for i,j in enumerate(C['id'])}
ZI={int(row['id']):row for row in Z}
pk={r['id']:r['pair'][:2] for r in json.loads((out/'selection.json').read_text())['accepted']['pairs']}
def row(j):
 r=C[CI[j]]
 return [float(r[i]) for i in ('ra','dec')]
def mem(url,first,last):
 for j in range(3):
  try:
   with urlopen(Request(url,headers={'Range':f'bytes={first}-{last}','Accept-Encoding':'identity'}),timeout=18) as r:
    assert r.status==206 and r.headers['Content-Range']==f'bytes {first}-{last}/164954880'
    a=r.read(last-first+1);assert len(a)==last-first+1
    return a
  except Exception as e:
   if j==2:raise
   time.sleep(.5*(j+1))
def header(b,k):
 fn=f'beacon_1526p3560_JWST_NIRCAM_MULTIPLE_{b}_drz_{k}.fits'
 url=f'https://beacon-jwst.s3.us-west-1.amazonaws.com/beacon_1526p3560/beacon_1526p3560_DRZ_IMAGES/{fn}'
 local=shared/fn
 if local.exists() and local.stat().st_size==164954880:
  hd=fits.open(local,memmap=True)[0]
  return dict(url=url,data=hd.data,w=WCS(hd.header).celestial,nx=hd.data.shape[1],ny=hd.data.shape[0])
 a=mem(url,0,28799); pos=next(i for i in range(0,len(a),80) if a[i:i+8]==b'END     ')
 offset=((pos+80+2879)//2880)*2880
 f=fits.Header.fromstring(a[:offset].decode())
 assert f['BITPIX']==-32 and f.get('BZERO',0)==0 and f.get('BSCALE',1)==1
 return dict(url=url,data=None,off=offset,w=WCS(f).celestial,nx=int(f['NAXIS1']),ny=int(f['NAXIS2']))
def recover(z,x,y):
 x0,x1,y0,y1=x-h,x+h+1,y-h,y+h+1;nx=z['nx'];off=z.get('off',None)
 assert 0<=x0<x1<=nx and 0<=y0<y1<=z['ny']
 if z['data'] is not None:a=z['data'][y0:y1,x0:x1];span=None
 else:
  i=off+4*(y0*nx+x0);j=off+4*((y1-1)*nx+x1)-1
  a=np.ndarray((2*h+1,2*h+1),dtype='>f4',buffer=mem(z['url'],i,j),strides=(4*nx,4));span=(i,j)
 return np.array(a,float),dict(sha256=hashlib.sha256(a.astype('>f4').tobytes()).hexdigest(),url=z['url'],byte_range=span)
def one(q):
 j,b=q;sz,rz=allh[b,'sci'],allh[b,'rms']
 ra,dc=row(j);x,y=map(float,sz['w'].world_to_pixel_values(ra,dc));xr,yr=map(float,rz['w'].world_to_pixel_values(ra,dc))
 assert np.hypot(x-xr,y-yr)<.05
 x,y=round(x),round(y)
 a,sa=recover(sz,x,y);r,sr=recover(rz,x,y)
 good=np.isfinite(a+r)&(r>0)
 m=np.median(a[good]);mad=max(float(np.median(abs(a[good]-m))*1.4826),1e-12)
 amp=np.arcsinh((a-m)/(2*mad));g=np.uint8(255*np.clip((amp+.6)/4.2,0,1)); g[~good]=30
 I=Image.fromarray(g[::-1]).convert('RGB');D=ImageDraw.Draw(I)
 Y,X=np.mgrid[-h:h+1,-h:h+1]
 aperture={}
 for t in pk.get(j,[]):
  xx,yy=map(float,sz['w'].world_to_pixel_values(*row(t))); dx,dy=xx-x,yy-y
  R=np.hypot(X-dx,Y-dy)
  ring=good&(R>=10)&(R<=16)
  if abs(dx)<h and abs(dy)<h:
   u,v=h+dx,h-dy;D.ellipse((u-4,v-4,u+4,v+4),outline='yellow')
   D.text((u-9,v+7),str(t),fill='yellow')
  for rad in (4.5,6.5,8.5):
   use=(R<rad)&good
   if use.sum()>15 and ring.sum()>20:
    bg=np.median(a[ring]);fl=float(np.sum(a[use]-bg)); er=float(np.sqrt(np.sum(r[use]**2)))
    aperture[f'{t}:{rad}']=dict(aperture_flux=fl,diagonal_rms=er,npix=int(use.sum()))
 return (j,b), (I,dict(id=j,band=b,x=x,y=y,valid=float(good.mean()),pixel_mad=mad,science=sa,rms=sr,aperture=aperture),a,r)
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
 allh=dict(zip([(b,k) for b in B for k in ('sci','rms')],ex.map(lambda p:header(*p),[(b,k) for b in B for k in ('sci','rms')])))
with concurrent.futures.ThreadPoolExecutor(max_workers=9) as ex:
 R=dict(ex.map(one,[(j,b) for j in ids for b in B]))
print(json.dumps(dict(n_views=len(R),min_coverage=min(o[1]['valid'] for o in R.values()))),flush=True)
panels={}
for k in range(0,len(ids),4):
 sub=ids[k:k+4]
 pane=Image.new('RGB',(155*6,170*len(sub)),(18,18,21));P=ImageDraw.Draw(pane)
 for q,j in enumerate(sub):
  for l,b in enumerate(B):
   im,d,_,_=R[j,b];pane.paste(im,(l*155,q*170));P.text((l*155+2,q*170+146),f'{j}  {b}  {d["valid"]:.0%}',fill='white')
 buf=io.BytesIO();pane.save(buf,format='JPEG',quality=80)
 panels[f'focus-{k//4+1}']=buf.getvalue()
receipts={f'{j}:{b}':o[1] for (j,b),o in R.items()}
print(json.dumps({k:len(v)*4//3+4 for k,v in panels.items()}),flush=True)
print(json.dumps({str(j):{str(i):{q:float(ZI[i][q]) for q in ('z_a','l68','u68','z_spec')} for i in [j]+pk.get(j,[])} for j in ids}),flush=True)
for k,v in panels.items(): (out/(k+'.jpg')).write_bytes(v)
(out/'focused-native-receipt.json').write_text(json.dumps(receipts,indent=2)+'\n')
np.savez_compressed(out/'focused-native.npz',**{f'{j}_{b}_{k}':o[2+i].astype('float32') for (j,b),o in R.items() for i,k in enumerate(('sci','rms'))})

