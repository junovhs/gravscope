"""Extract original Webb band cutouts using each mosaic's own WCS."""
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.table import Table
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
bands=['F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W']
C=fits.getdata(next(Path().glob('*master.fits')),1)
Z=Table.read(next(Path().glob('*zout')),format='ascii.commented_header')
z={int(a['id']):{k:float(a[k]) if np.isfinite(a[k]) else None for k in ['z_a','l68','u68','z_spec']} for a in Z}
idx={int(a['id']):i for i,a in enumerate(C)}
pos=np.array([C['ra']*np.cos(np.deg2rad(-12.07)),C['dec']]).T
valid=np.isfinite(pos).all(1)
vv=np.where(valid)[0]; tree=cKDTree(pos[valid])
ids=[int(s) for s in sys.argv[1:]]
def fobj(a):
 return {'id':int(a['id']),'ra':float(a['ra']),'dec':float(a['dec']),'mag':float(a['MAG_AUTO']),'z':z.get(int(a['id'])),'flux':{b:[float(a[k+'_JWST_NIRCAM_MULTIPLE_'+b]) if np.isfinite(a[k+'_JWST_NIRCAM_MULTIPLE_'+b]) else None for k in ['f','e']] for b in bands}}
raw={}; meta={}
preview=Image.new('RGB',(8*133,len(ids)*158),'#171b24');draw=ImageDraw.Draw(preview)
for col,b in enumerate(bands):
 p=next(Path().glob('*'+b+'_drz_sci.fits'))
 with fits.open(p,memmap=True) as h:
  s=h[0] if h[0].data is not None else h[1]
  w=WCS(s.header).celestial;tx,ty=w.world_to_pixel_values(C['ra'],C['dec'])
  scale=np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix)))*3600
  half=round(3.8/scale)
  for r,i in enumerate(ids):
   k=idx[i]; x,y=int(np.rint(tx[k])),int(np.rint(ty[k])); a=s.data[max(0,y-half):y+half+1,max(0,x-half):x+half+1].astype(np.float32)
   mask=np.isfinite(a)&(a!=0)
   raw[f'{i}_{b}']=a
   meta.setdefault(str(i),dict(center=fobj(C[k]),neighbors=[fobj(C[j]) for j in vv[tree.query_ball_point(pos[k],3.7/3600)] if j!=k],coverage={})); meta[str(i)]['coverage'][b]={'valid_fraction':float(mask.sum()/(2*half+1)**2),'x':x,'y':y,'scale_arcsec':float(scale),'half_pix':half}
   draw.text((col*133+3,r*158+135),f'{i} {b} {mask.sum()/(2*half+1)**2:.0%}',fill='white')
   if mask.sum()<16:continue
   center=float(np.median(a[mask]));noise=float(np.median(np.abs(a[mask]-center))*1.4826)
   intensity=np.arcsinh(np.maximum((a-center)/max(noise,1e-8),0)/2)/np.arcsinh(22/2); intensity[~mask]=0
   im=Image.fromarray(np.uint8(np.clip(intensity[::-1],0,1)*255)).resize((130,130),Image.Resampling.BILINEAR).convert('RGB');preview.paste(im,(col*133,r*158))
for item in meta.values():
 item['neighbors'].sort(key=lambda a: np.hypot((a['ra']-item['center']['ra'])*.978,a['dec']-item['center']['dec']))
Path('native-2325.json').write_text(json.dumps(meta,indent=2,allow_nan=False))
np.savez_compressed('native-2325.npz',**raw)
preview.save('native-2325.jpg',quality=89)
paths=['catalog-receipt.json']+[p.name for p in Path().glob('*.fits')]+[p.name for p in Path().glob('*.zout')]
def digest(p):
 with open(p,'rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
urls={u.strip().split('/')[-1]:u.strip() for u in Path('urllist').read_text().splitlines()}
records=json.loads(Path('catalog-receipt.json').read_text()) + [dict(path=p,url=urls[p],size=Path(p).stat().st_size,sha256=digest(p)) for p in sorted(paths) if p in urls]
Path('original-inputs.json').write_text(json.dumps(records,indent=2)+'\n')
