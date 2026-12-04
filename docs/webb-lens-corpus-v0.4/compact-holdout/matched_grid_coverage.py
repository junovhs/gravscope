"""Offline mask-only 96x96 matching preflight; no rendered image or score."""
import hashlib,json
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
target=Path('MACS1149-GGL1-native')
c=[177.4028221,22.4366292]
N=96;scale=.06
w=WCS(naxis=2);w.wcs.crpix=[(N+1)/2]*2;w.wcs.cdelt=[-scale/3600,scale/3600];w.wcs.crval=c;w.wcs.ctype=['RA---TAN','DEC--TAN']
yy,xx=np.mgrid[:N,:N];radial=np.hypot(xx-(N-1)/2,yy-(N-1)/2)*scale
world=w.pixel_to_world_values(xx,yy)
result=dict(center=c,tan_pixel_scale_arcsec=scale,grid=[N,N],side_arcsec=N*scale,per_band={},scored=False,rendered=False,viewed=False)
joint=np.ones((N,N),dtype=bool)
for band in ('f115w','f150w','f277w','f444w'):
 r=json.loads((target/(band+'.json')).read_text())
 hb=(target/(band+'-sci.header')).read_bytes()
 assert hashlib.sha256(hb).hexdigest()==next(x['sha256'] for x in r['headers'] if x['extension']=='SCI')
 h=fits.Header.fromstring(hb.decode('ascii'),sep='');s=WCS(h).celestial
 sx,sy=s.world_to_pixel_values(*world);x0,y0,*_=r['box_xyxy']
 dx=np.floor(sx).astype(int)-x0;dy=np.floor(sy).astype(int)-y0
 sci=np.load(target/(band+'-sci.npy'),allow_pickle=False);wht=np.load(target/(band+'-wht.npy'),allow_pickle=False)
 for nm,a in [('SCI',sci),('WHT',wht)]:assert hashlib.sha256(a.tobytes()).hexdigest()==r[nm]['sha256_native_big_endian']
 assert dx.min()>=0 and dx.max()+1<sci.shape[1] and dy.min()>=0 and dy.max()+1<sci.shape[0]
 ok=np.isfinite(sci)&np.isfinite(wht)&(wht>0)
 good=ok[dy,dx]&ok[dy+1,dx]&ok[dy,dx+1]&ok[dy+1,dx+1]
 result['per_band'][band]=dict(valid=int(good.sum()),total=good.size,missing_nearest_radius_arcsec=float(radial[~good].min()) if not good.all() else None)
 joint &= good
result['joint']=dict(valid=int(joint.sum()),total=joint.size,invalid_grid_indices_yx=np.argwhere(~joint).tolist(),valid_inside_2arcsec=int((joint&(radial<=2)).sum()),total_inside_2arcsec=int((radial<=2).sum()))
Path('matched-grid-coverage.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
