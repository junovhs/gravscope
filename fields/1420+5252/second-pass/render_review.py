"""Native observed images with catalog and fixed withheld model coordinates."""
from pathlib import Path
from PIL import Image,ImageDraw
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import json,numpy as np
from second_pass import stretch_gray
P=Path('field');O=Path('run')
c=fits.getdata(next(P.glob('*master.fits')),1)
pos=SkyCoord(c['ra'].astype(float),c['dec'].astype(float),unit='deg')
ix={int(j):i for i,j in enumerate(c['id'])}
cases=[(10586,10606,10274),(9774,10296,11119),(11529,11933,9579),(7254,7298,7386)]
labels=['Score-blind apparent arcs; missing bright roots','Highest-z apparent pair; no predicted repeats','Two spectroscopic z~7.19 neighbors; wrong brightness order','Spectroscopic z=7.176 anchor; geometry fails']
roots=json.load(open(O/'withheld-roots.json'))
im=Image.new('RGB',(4*210,4*235),'#121820');d=ImageDraw.Draw(im)
bands=['F150W','F277W','F356W','F444W']
arrays={}
for i,(H,A,B) in enumerate(cases):
 key=f'{H}:{A}/{B}';coords=[pos[ix[r]] for r in (H,A,B)]
 label=[f'L {H}',f'A {A}',f'B {B}']
 cols=['#7de0ff','#f9dc8d','#84e6b8']
 for r in roots:
  if r['case']==key and r['model']==0:
   coords.append(SkyCoord(*r['icrs'],unit='deg'));label.append('predicted');cols.append('#f5a3aa')
 for j,band in enumerate(bands):
  with fits.open(next(P.glob('*'+band+'_drz_sci.fits')),memmap=True) as h:
   w=WCS(h[0].header).celestial;x,y=map(float,w.world_to_pixel(pos[ix[H]]));x,y=round(x),round(y)
   n=146; a=np.full((2*n+1,2*n+1),np.nan,dtype='float32')
   x0,x1=max(0,x-n),min(x+n+1,h[0].data.shape[1]);y0,y1=max(0,y-n),min(y+n+1,h[0].data.shape[0])
   a[y0-y+n:y1-y+n,x0-x+n:x1-x+n]=h[0].data[y0:y1,x0:x1]
   arrays[f'{H}_{band}']=a
  ox,oy=j*210,i*235
  base=Image.fromarray(stretch_gray(a)[::-1]).resize((204,204),Image.Resampling.BILINEAR)
  im.paste(base,(ox,oy+15));d.text((ox+4,oy+1),band,fill='white')
  for p,q,col in zip(coords,label,cols):
   lx,ly=map(float,w.world_to_pixel(p));u=ox+(lx-x+n)*204/(2*n+1);v=oy+15+204-(ly-y+n)*204/(2*n+1)
   if ox+5<u<ox+199 and oy+20<v<oy+214:
    d.ellipse((u-3,v-3,u+3,v+3),outline=col); d.text((u+4,v-6),q if j in (0,2) else q.split()[0],fill=col)
  length=int(round(204/(2*n+1)/.0315)); d.line((ox+7,oy+205,ox+7+length,oy+205),fill='white',width=2);d.text((ox+8,oy+191),'1 arcsec',fill='white')
 d.text((4,oy+221),labels[i],fill='white')
im.save(O/'observed-1420.jpg',quality=85,optimize=True)
np.savez_compressed(O/'focused-display-arrays.npz',**arrays)
