"""Review-only standardized color views and coverage, never use these as training labels."""
import io, json, hashlib
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image,ImageDraw
from query_irsa import targets
root=Path('verified')
records={}
for p in [root/'receipts.json',*root.glob('receipts-*.json')]:
 if p.is_file():
  for r in json.loads(p.read_text()):records[(r['key'],r['band'])]=r
bands=['f115w','f150w','f277w','f444w']
tiles=[]
for k, (name,tile,ra,dec) in targets.items():
 if not all((k,b) in records and 'paired_grid_valid' in records[k,b] for b in bands): continue
 stack=np.stack([np.load(root/(k+'-'+b+'-aligned.npy'),allow_pickle=False) for b in bands])
 ok=np.isfinite(stack).all(axis=0)
 assert ok.shape==(96,96)
 def view(a):
  lo,hi=np.percentile(a[ok],[2,99.8])
  v=np.clip((np.nan_to_num(a,nan=lo)-lo)/(hi-lo),0,1)
  return np.arcsinh(9*v)/np.arcsinh(9)
 colors=[view(stack[3]),view(stack[2]),view(stack[1])]
 rgb=np.ascontiguousarray(np.uint8(255*np.stack(colors,axis=-1)[::-1]))
 rgb[~ok[::-1]]=[34,34,40]
 im=Image.fromarray(rgb)
 im.save(root/(k+'-review-rgb.png'))
 margins=[n for n in range(46) if ok[n:96-n,n:96-n].all()]
 largest=96-2*min(margins) if margins else 0
 counts=[int(np.isfinite(v).sum()) for v in stack]
 tiles.append((im,k,name,tile,counts,int(ok.sum()),largest))
print(json.dumps([dict(key=k,id=n,tile=t,per_band=c,joint=j,largest_full_center_square=sz,original_support_px=96**2) for _,k,n,t,c,j,sz in tiles],indent=2))
sheet=Image.new('RGB',(880,252*((len(tiles)+3)//4)),(14,18,26)); d=ImageDraw.Draw(sheet)
for i,(im,k,n,t,c,j,sz) in enumerate(tiles):
 x=i%4*220+12;y=i//4*252+8
 sheet.paste(im.resize((192,192),Image.Resampling.NEAREST),(x,y))
 d.text((x,y+198),f'{n}  {t}',fill='white')
 d.text((x,y+215),f'joint {j}/9216; center {sz}px',fill='#9bd1e5')
sheet.save('science-review.png')
