"""Native observation evidence sheet, no model-generated light displayed."""
import argparse,json
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np
from PIL import Image,ImageDraw
p=argparse.ArgumentParser();p.add_argument('survey',type=Path); a=p.parse_args();d=a.survey
rows=json.loads((d/'shared-foreground-geometry.json').read_text())[:2]
bands=['f090w','f150w','f277w','f444w']; dim=172
fig=Image.new('RGB',(len(bands)*dim,2*(dim+23)+39),'#08121e');dr=ImageDraw.Draw(fig)
dr.text((8,3),'GOODS-S native data | L (amber), A (cyan), B (pink), example withheld roots (lime)',fill='#e4eefb')
for j,b in enumerate(bands):dr.text((j*dim+9,21),b.upper(),fill='#e4eefb')
for i,q in enumerate(rows):
 A,B,L=(SkyCoord(t['ra'],t['dec'],unit='deg') for t in q['components'])
 roots=[]
 models=q.get('geometry',{}).get('best_conditional_models',[])
 if models:
  for r in models[0]['roots']:
   if r['min_offset_to_catalog_anchors']>.25:roots.append(L.spherical_offsets_by(*[u.arcsec*v for v in r['xy_arcsec']]))
 for j,b in enumerate(bands):
  case=q['cases'][0]; filename=d/'native'/f'S{case:02d}-{b}.fits'
  with fits.open(filename,memmap=True) as h:
   D=h[0].data.astype(float); good=np.isfinite(D)&np.isfinite(h[1].data)&(h[1].data>0);w=WCS(h[0].header).celestial
  lx,ly=map(float,w.world_to_pixel(L));xy=np.meshgrid(np.arange(D.shape[1]),np.arange(D.shape[0]));r=np.hypot(xy[0]-lx,xy[1]-ly)
  z=D[(r>55)&good]; med=float(np.median(z)); n=float(1.4826*np.median(abs(z-med)))
  scl=np.arcsinh(np.clip((D-med)/(2.3*n),0,26))/np.arcsinh(26)
  show=np.where(good,scl,0)
  im=Image.fromarray(np.flipud(np.uint8(show*255))).convert('RGB').resize((dim,dim),Image.Resampling.BILINEAR)
  bx=j*dim;by=i*(dim+23)+38;fig.paste(im,(bx,by))
  for k,(t,col) in enumerate(list(zip([L,A,B],['#ffbf33','#56dbff','#ff6fb9']))+[(x,'#96f040') for x in roots]):
   rx,ry=map(float,w.world_to_pixel(t));x=bx+(rx+.5)*dim/D.shape[1];y=by+(D.shape[0]-.5-ry)*dim/D.shape[0]
   if bx<x<bx+dim and by<y<by+dim:
    dr.ellipse((x-4,y-4,x+4,y+4),outline=col,width=1);dr.text((x+5,y-4),['L','A','B','X1','X2'][k],fill=col)
  if j==0:
   dr.text((bx+5,by+dim+2),'S'+('/S'.join(str(v) for v in q['cases']))+f' | z ~ {q["components"][0]["z"]:.3f}',fill='#e4eefb')
fig.save(d/'shared-foreground-native-evidence.jpg',quality=94,optimize=True)
