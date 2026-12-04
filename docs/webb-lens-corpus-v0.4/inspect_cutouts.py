"""Fetch native IRSA service SCI cutouts, verify their parent-grid registration, and match independent weights when possible."""
import concurrent.futures as cf, io, hashlib, json, math, re, sys, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates
from PIL import Image
from query_irsa import targets
B={'f115w': '30mas', 'f150w': '30mas', 'f277w': '60mas', 'f444w': '60mas'}
N=96;pix=.06; CAP=24*1024**2
def sha(b):return hashlib.sha256(b).hexdigest()
def get(u,lo,hi,identity=None):
 assert 0<=lo<=hi and hi-lo+1<=CAP,(lo,hi)
 with urllib.request.urlopen(urllib.request.Request(u,headers={'Range':f'bytes={lo}-{hi}','Accept-Encoding':'identity'}),timeout=23) as r:
  rg=r.headers.get('Content-Range',''); m=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',rg)
  assert r.status==206 and m and tuple(map(int,m.groups()[:2]))==(lo,hi), (u,r.status,rg)
  assert r.headers.get('Content-Encoding','identity').lower()=='identity'
  this=(int(m[3]),r.headers.get('ETag'),r.headers.get('Last-Modified'))
  assert identity is None or identity==this,(identity,this)
  d=r.read(hi-lo+2);assert len(d)==hi-lo+1
  return d,this,dict(http=206,content_range=rg,sha256=sha(d),bytes=len(d))
def grid(r,w):
 g=WCS(naxis=2);g.wcs.crpix=[(N+1)/2]*2;g.wcs.crval=[r['ra'],r['dec']];g.wcs.cdelt=[-pix/3600,pix/3600];g.wcs.ctype=['RA---TAN','DEC--TAN']
 yy,xx=np.mgrid[:N,:N];x,y=w.world_to_pixel_values(*g.pixel_to_world_values(xx,yy))
 return g,x,y
base='https://irsa.ipac.caltech.edu/data/COSMOS/images/COSMOS-Web_Jan24/NIRCam/v0.8/sci_mosaics/'
root=Path('verified');root.mkdir(exist_ok=True)
def fetch_sci(item):
 key,band,url,stem=item
 name,tile,ra,dec=targets[key]
 path=root/(key+'-'+band+'-sci.fits')
 if path.exists(): d=path.read_bytes()
 else:
  with urllib.request.urlopen(url,timeout=38) as r:
   assert r.status==200
   d=r.read(900001)
 assert 0<len(d)<900001 and d[:8]==b'SIMPLE  '
 hdu=fits.open(io.BytesIO(d),memmap=False); h=hdu[0].header;a=hdu[0].data
 assert a is not None and a.ndim==2 and all(100<=n<=300 for n in a.shape)
 assert h.get('BUNIT','').lower()=='mjy/sr',h.get('BUNIT')
 w=WCS(h).celestial;g,x,y=grid({'ra':ra,'dec':dec},w)
 assert x.min()>=0 and y.min()>=0 and x.max()<=a.shape[1]-2 and y.max()<=a.shape[0]-2
 xx=np.floor(x).astype(int); yy=np.floor(y).astype(int);m=np.isfinite(a)&(a!=0)
 sm=m[yy,xx]&m[yy+1,xx]&m[yy,xx+1]&m[yy+1,xx+1]
 rate=int(sm.sum()); path.write_bytes(d)
 rec=dict(key=key,id=name,band=band,tile=tile,parent=base+stem,url=url,bytes=len(d),sha256=sha(d),shape_yx=list(a.shape),bunit=h.get('BUNIT'),provisional_nonzero_sci_grid=rate,grid_total=sm.size)
 return rec,a,w,g,x,y
def hdr(url):
 d,e,q=get(url,0,23039)
 off=next(i for i in range(0,len(d),80) if d[i:i+8]==b'END     ')
 start=(off+80+2879)//2880*2880
 h=fits.Header.fromstring(d[:start].decode('ascii'),sep='')
 assert h['NAXIS']==2 and h['BITPIX']==-32 and h.get('BSCALE',1)==1 and h.get('BZERO',0)==0
 return h,start,e,q
def parent_slice(url,meta,x0,y0,nx,ny):
 h,start,identity,q=meta
 width=h['NAXIS1']
 assert x0>=0 and y0>=0 and x0+nx<=width and y0+ny<=h['NAXIS2']
 lo=start+4*(y0*width+x0); hi=start+4*((y0+ny-1)*width+x0+nx)-1
 d,_,rc=get(url,lo,hi,identity)
 return np.ndarray((ny,nx),dtype='>f4',buffer=d,strides=(4*width,4)).copy(),rc
def register(parent,sci,a):
 yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]
 px,py=parent.world_to_pixel_values(*sci.pixel_to_world_values(xx,yy))
 rx=px-xx;ry=py-yy;x0,y0=round(float(np.median(rx))),round(float(np.median(ry)))
 err=float(max(np.max(abs(rx-x0)),np.max(abs(ry-y0))))
 assert err<.005, err
 return x0,y0,err
def finish(x,metas):
 rec,a,w,g,gx,gy=x
 url=rec['parent'];wu=url[:-8]+'wht.fits'
 s=metas[url].result(); ww=metas[wu].result()
 assert s[0]['EXTNAME'].lower()=='sci' and ww[0]['EXTNAME'].lower()=='wht'
 assert (s[0]['NAXIS1'],s[0]['NAXIS2'])==(ww[0]['NAXIS1'],ww[0]['NAXIS2'])
 po=WCS(s[0]).celestial
 dx,dy,err=register(po,w,a)
 if WCS(ww[0]).celestial.naxis==2: assert register(WCS(ww[0]).celestial,w,a)[:2]==(dx,dy)
 # Read a single exact parent row first, to establish the independent SCI values.
 yc=a.shape[0]//2
 native,native_rc=parent_slice(url,s,dx,dy+yc,a.shape[1],1)
 assert np.array_equal(a[yc:yc+1],native,equal_nan=True),'SCI parent row differs'
 rec.update(parent_registration_max_px=err,parent_offset_xy=[dx,dy],exact_parent_sci_center_row=native_rc,parent_wht_header_range=ww[3],parent_wht_identity=ww[2])
 # Weight window needs only the requested common tangent-plane pixels and their bilinear support.
 x0,y0=int(np.floor(gx.min())),int(np.floor(gy.min()))
 x1,y1=int(np.floor(gx.max()))+2,int(np.floor(gy.max()))+2
 sw=a[y0:y1,x0:x1]
 c,rc=parent_slice(wu,ww,dx+x0,dy+y0,x1-x0,y1-y0)
 mask=np.isfinite(sw)&np.isfinite(c)&(c>0)
 rec['nonzero_sci_positive_wht_mask_mismatch_native']=int(np.count_nonzero((np.isfinite(sw)&(sw!=0))!=(np.isfinite(c)&(c>0))))
 mx=np.floor(gx).astype(int)-x0;my=np.floor(gy).astype(int)-y0
 good=mask[my,mx]&mask[my+1,mx]&mask[my,mx+1]&mask[my+1,mx+1]
 rec.update(wht=rc,wht_sha256=sha(c.tobytes()),wht_starts_xy_in_service_sci=[x0,y0],wht_shape_yx=list(c.shape),
            wht_positive_native=int((np.isfinite(c)&(c>0)).sum()),paired_grid_valid=int(good.sum()),weight_units=ww[0].get('BUNIT'))
 np.save(root/(rec['key']+'-'+rec['band']+'-native-wht.npy'),c,allow_pickle=False)
 aligned=map_coordinates(a.astype(float),[gy,gx],order=1,mode='constant',cval=np.nan)
 aligned[~good]=np.nan
 np.save(root/(rec['key']+'-'+rec['band']+'-aligned.npy'),aligned,allow_pickle=False)
 return rec
jobs=[]
for k,(_,tile,_,_) in targets.items():
 if len(sys.argv)>1 and k not in sys.argv[1:]: continue
 if not Path(k+'.xml').is_file(): continue
 urls=[e.text.strip() for e in ET.parse(k+'.xml').findall('./images/cutouts/fits')]
 for b,res in B.items():
  suffix=f'mosaic_nircam_{b}_COSMOS-Web_{res}_{tile}_v0_8_sci.fits'
  matching=[u for u in urls if u.endswith(suffix)]
  if len(matching)!=1:
   print('PRODUCT_NOT_UNIQUE',k,b,matching,flush=True);continue
  jobs.append((k,b,matching[0],suffix))
rs=[]
outfile=root/('receipts-'+('-'.join(sys.argv[1:]) or 'all')+'.json')
with cf.ThreadPoolExecutor(max_workers=8) as p:
 fut={p.submit(fetch_sci,i):i[:2] for i in jobs}; data=[]
 for f in cf.as_completed(fut):
  try:
   x=f.result();data.append(x);print('SCI',json.dumps(x[0]),flush=True)
  except Exception as e:rs.append(dict(key=fut[f][0],band=fut[f][1],science_error=repr(e)));print('SCI_FAIL',rs[-1],flush=True)
 urls={u for x in data for u in (x[0]['parent'],x[0]['parent'][:-8]+'wht.fits')}
 metas={u:p.submit(hdr,u) for u in urls}
 fut={p.submit(finish,x,metas):x[0] for x in data}
 for f in cf.as_completed(fut):
  rec=fut[f]
  try:f.result()
  except Exception as e:rec['parent_weight_error']=repr(e)
  rs.append(rec); print('PAIR',json.dumps(rec),flush=True)
  outfile.write_text(json.dumps(sorted(rs,key=lambda t:(t['key'],t['band'])),indent=2)+'\n')
