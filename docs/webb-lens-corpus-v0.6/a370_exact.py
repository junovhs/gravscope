"""Strict native Stage 3 unviewed cutouts; never score/render. Extract SCI and WHT by range."""
import email.utils, argparse,concurrent.futures as cf,hashlib,json,math,re,urllib.request, warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
warnings.simplefilter('ignore',FITSFixedWarning)
ap=argparse.ArgumentParser()
ap.add_argument('--target',default='MACS1149-GGL1')
ap.add_argument('--ra',type=float,default=177.4028221)
ap.add_argument('--dec',type=float,default=22.4366292)
ap.add_argument('--stem',default='jw01199-o005_t001')
ap.add_argument('--band',nargs='+',default=['f115w','f150w','f277w','f444w'])
arg=ap.parse_args()
root=Path(arg.target+'-native');root.mkdir(exist_ok=True)
def sha(d):return hashlib.sha256(d).hexdigest()
def subrange(u,lo,hi,prior=None):
 assert 0<=lo<=hi and hi-lo+1<=20_000_000
 req=urllib.request.Request(u,headers={'Range':f'bytes={lo}-{hi}','Accept-Encoding':'identity'})
 with urllib.request.urlopen(req,timeout=40) as r:
  cr=r.headers.get('Content-Range','')
  m=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',cr)
  assert r.status==206 and m and tuple(map(int,m.groups()[:2]))==(lo,hi), (r.status,cr)
  assert r.headers.get('Content-Encoding','identity').lower()=='identity'
  identity=(r.url,int(m[3]),r.headers.get('ETag'),r.headers.get('Last-Modified'))
  assert prior is None or identity==prior,(identity,prior)
  b=r.read(hi-lo+2);assert len(b)==hi-lo+1
 return b,identity,dict(byte_start=lo,byte_end=hi,sha256=sha(b),bytes=len(b),status=206)
def hdu(u,pos,prior):
 d,identity,rc=subrange(u,pos,pos+57_600-1,prior)
 end=next(i for i in range(0,len(d),80) if d[i:i+8]==b'END     ')
 skip=(end+80+2879)//2880*2880
 hd=fits.Header.fromstring(d[:skip].decode('ascii'),sep='')
 dims=[hd[f'NAXIS{k+1}'] for k in range(hd['NAXIS'])]
 nn=(math.prod(dims) if dims else 0)*abs(hd['BITPIX'])//8+hd.get('PCOUNT',0)
 return hd,pos+skip,pos+skip+(nn+2879)//2880*2880,identity,rc,sha(d[:skip])
def check(band):
 fname=f'{arg.stem}_nircam_clear-{band}_i2d.fits'
 url='https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:JWST/product/'+fname
 rec=dict(url=url,fname=fname,band=band,headers=[])
 try:
  h0,p0,p1,id0,r0,s0=hdu(url,0,None)
  assert id0[1]==1209594240 and id0[2].strip('"')=='6ac15797-4818f180' and email.utils.parsedate_to_datetime(id0[3]).isoformat()=='2026-10-03T19:29:27+00:00',id0
  total=id0[1];rec.update(identity=id0,primary_filter=h0.get('FILTER'),primary_header_sha256=s0)
  assert h0.get('FILTER','').lower()==band, h0.get('FILTER')
  found={}
  for i in range(10):
   hd,p,nex,ident,r,sh=hdu(url,p1,id0)
   label=hd.get('EXTNAME','')
   rec['headers'].append(dict(extension=label,data_offset=p,sha256=sh,source=r))
   if label in ('SCI','WHT'):found[label]=(hd,p)
   if len(found)==2: break
   assert nex>p1 and nex<total
   p1=nex
  assert set(found)=={'SCI','WHT'}
  hs,ps=found['SCI'];hw,pw=found['WHT']
  dim=(hs['NAXIS1'],hs['NAXIS2'])
  assert dim==(hw['NAXIS1'],hw['NAXIS2'])
  assert all(h['BITPIX']==-32 and h.get('BSCALE',1)==1 and h.get('BZERO',0)==0 for h in [hs,hw])
  w=WCS(hs).celestial
  g=WCS(naxis=2);g.wcs.crval=[arg.ra,arg.dec];g.wcs.crpix=[48.5,48.5];g.wcs.cdelt=[-.06/3600,.06/3600];g.wcs.ctype=['RA---TAN','DEC--TAN']
  yy,xx=np.mgrid[:96,:96];x,y=w.world_to_pixel_values(*g.pixel_to_world_values(xx,yy))
  a0,b0=int(np.floor(x.min())),int(np.floor(y.min()));a1,b1=int(np.floor(x.max()))+2,int(np.floor(y.max()))+2
  assert dim==(9876,4373) and a0>=6452 and b0>=3302 and a1<=6686 and b1<=3537,(dim,[a0,b0,a1,b1])
  a0,b0,a1,b1=6452,3302,6686,3537
  rec.update(native_shape_xy=dim,box_xyxy=[a0,b0,a1,b1],science_unit=hs.get('BUNIT'))
  assert 0<=a0<a1<=dim[0] and 0<=b0<b1<=dim[1], (a0,b0,a1,b1,dim)
  if WCS(hw).celestial.naxis==2:
   for u,v in zip((x,y),WCS(hw).celestial.world_to_pixel_values(*g.pixel_to_world_values(xx,yy))):assert np.max(abs(u-v))<.001
   rec['wht_celestial_alignment']='independent WHT WCS matches SCI'
  else:rec['wht_celestial_alignment']='same Stage 3 product WHT, same dimensions, native same indices; WHT lacks celestial WCS'
  planes={}
  for nm,(hh,off) in found.items():
   lo=off+4*(b0*dim[0]+a0);hi=off+4*((b1-1)*dim[0]+a1)-1
   ex={"SCI":[130502576,139747447,"10f84b51e2fa27afda7ab3f8fb8dd9fe91246ea757ace18d6247e9fa624844bd"],"WHT":[648764336,658009207,"7be5a7b244a569e78a770507fb21092e74b3fa3b9db4a002ab916d691e67de63"]}[nm]
   assert [lo,hi]==ex[:2]
   d,i,r=subrange(url,lo,hi,id0)
   assert r['sha256']==ex[2]
   v=np.ndarray((b1-b0,a1-a0),dtype='>f4',buffer=d,strides=(4*dim[0],4)).copy()
   fp=root/(band+'-'+nm.lower()+'.npy');np.save(fp,v,allow_pickle=False)
   planes[nm]=v
   rec[nm]=dict(source=r,sha256_native_big_endian=sha(v.tobytes()),sha256_npy=sha(fp.read_bytes()))
  valid=np.isfinite(planes['SCI'])&np.isfinite(planes['WHT'])&(planes['WHT']>0)
  x0=np.floor(x).astype(int)-a0;y0=np.floor(y).astype(int)-b0
  good=valid[y0,x0]&valid[y0+1,x0]&valid[y0,x0+1]&valid[y0+1,x0+1]
  np.save(root/(band+'-joint-mask.npy'),good,allow_pickle=False)
  rec.update(joint_mask_sha256=sha(good.tobytes()),native_valid_pixels=int(valid.sum()),native_total_pixels=valid.size,tan_grid_valid_pixels=int(good.sum()),tan_grid_total_pixels=good.size)
 except Exception as e:rec['error']=repr(e)
 print(json.dumps(rec),flush=True)
 (root/(band+'.json')).write_text(json.dumps(rec,indent=2)+'\n')
 return rec
with cf.ThreadPoolExecutor(4) as p: rs=list(p.map(check,arg.band))
Path(arg.target+'-stage3.json').write_text(json.dumps(dict(target=arg.target,center_icrs_deg=[arg.ra,arg.dec],same_assoc=arg.stem,grid='96 x 96 TAN square 5.76 arcsec; covers all four bilinear neighbors at every required pixel',scored=False,viewed=False,products=rs),indent=2)+'\n')

