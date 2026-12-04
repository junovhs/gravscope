"""Audit coverage only from native arrays. No SCI intensity displayed or scored."""
import concurrent.futures as cf, hashlib, json, re,urllib.request,warnings
from pathlib import Path
import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np
warnings.simplefilter('ignore',FITSFixedWarning)
targets=json.load(open('published-astrometry-and-mast-polygons.json'))
def sha(x):return hashlib.sha256(x).hexdigest()
def audit(fp):
 r=json.loads(fp.read_text()); obj=fp.parent.name[:-7]; name=r['band']
 if 'error' in r:return dict(obj=obj,band=name,error=r['error'])
 assert fp.parent.name.endswith('-native')
 ext=next(x for x in r['headers'] if x['extension']=='SCI')
 offset=ext['source']['byte_start'];end=ext['source']['byte_end']
 rq=urllib.request.Request(r['url'],headers={'Range':f'bytes={offset}-{end}','Accept-Encoding':'identity'})
 with urllib.request.urlopen(rq,timeout=24) as f:
  assert f.status==206 and f.headers.get('Content-Range')==f"bytes {offset}-{end}/{r['identity'][1]}"
  assert [f.url,r['identity'][1],f.headers.get('ETag'),f.headers.get('Last-Modified')]==r['identity']
  d=f.read(end-offset+2)
 assert len(d)==end-offset+1 and sha(d)==ext['source']['sha256']
 b=d[:ext['data_offset']-offset];assert sha(b)==ext['sha256']
 (fp.parent/(name+'-sci.header')).write_bytes(b)
 ws=WCS(fits.Header.fromstring(b.decode('ascii'),sep='')).celestial
 ctr=targets[obj]['lens_center']
 g=WCS(naxis=2);g.wcs.crval=ctr;g.wcs.crpix=[112.5,112.5];g.wcs.cdelt=[-8/224/3600,8/224/3600];g.wcs.ctype=['RA---TAN','DEC--TAN']
 xx,yy=np.meshgrid(np.arange(224),np.arange(224))
 x,y=ws.world_to_pixel_values(*g.pixel_to_world_values(xx,yy));x0,y0,*_=r['box_xyxy']
 a=np.load(fp.parent/(name+'-sci.npy'),allow_pickle=False);w=np.load(fp.parent/(name+'-wht.npy'),allow_pickle=False)
 assert sha(a.tobytes())==r['SCI']['sha256_native_big_endian'] and sha(w.tobytes())==r['WHT']['sha256_native_big_endian']
 mask=np.isfinite(a)&np.isfinite(w)&(w>0)
 def nearest_support(x,y):
  xi=np.floor(x).astype(int)-x0;yi=np.floor(y).astype(int)-y0
  return mask[yi,xi]&mask[yi+1,xi]&mask[yi,xi+1]&mask[yi+1,xi+1]
 supported=nearest_support(x,y)
 assert int(supported.sum())==r['tan_grid_valid_pixels']
 radial=np.hypot(xx-111.5,yy-111.5)*8/224
 image_coords=np.array([z['icrs_deg'] for z in targets[obj]['observed_image_astrometry']])
 xp,yp=ws.world_to_pixel_values(image_coords[:,0],image_coords[:,1])
 counts=dict(obj=obj,band=name,npixels=int(supported.size),support=int(supported.sum()),support_inside_2arcsec=int((supported&(radial<=2)).sum()),pixels_inside_2arcsec=int((radial<=2).sum()),closest_missing_radius_arcsec=float(radial[~supported].min()) if not supported.all() else None,nominal_image_positions_valid=nearest_support(xp,yp).tolist(),native_finite_sci=int(np.isfinite(a).sum()),native_nonzero_finite_sci=int((np.isfinite(a)&(a!=0)).sum()),native_positive_finite_wht=int((np.isfinite(w)&(w>0)).sum()))
 print(json.dumps(counts),flush=True)
 return counts
fps=sorted(Path('.').glob('*-native/f????.json'))
with cf.ThreadPoolExecutor(5) as p: rs=list(p.map(audit,fps))
Path('compact-pixel-gap-audit.json').write_text(json.dumps(rs,indent=2)+'\n')
