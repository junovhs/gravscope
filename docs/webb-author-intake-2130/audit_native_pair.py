import hashlib,json,zipfile
from pathlib import Path
import numpy as np
from astropy.io import fits
from PIL import Image,ImageDraw
r=json.load(open('native-pair-receipt.json'))
retry=json.load(open('native-short-receipt.json'))
out=sorted([x for x in r if x['cutouts']]+retry,key=lambda x:int(x['filter'][1:-1]))
assert len(out)==4 and all(len(x['cutouts'])==2 for x in out)
a=Image.new('L',(680,348));draw=ImageDraw.Draw(a)
for c,v in enumerate(out):
 draw.text((c*170+6,3),v['filter'].upper(),fill=240)
 for j,p in enumerate(v['cutouts']):
  f=Path('native-pair')/p['fits']
  assert hashlib.sha256(f.read_bytes()).hexdigest()==p['sha256']
  with fits.open(f, checksum=True) as hd:
   im=hd['SCI'].data; wt=hd['WHT'].data
   good=np.isfinite(im)&np.isfinite(wt)&(wt>0)
   assert int(good.sum())==p['valid_pixels'] and bool(good.all())==p['coverage_pass']
  v0,v1=np.quantile(im[good],[.03,.997])
  v1=max(v1,v0+1e-12)
  z=np.arcsinh(8*np.clip((im-v0)/(v1-v0),0,1))/np.arcsinh(8)
  pic=Image.fromarray(np.rint(255*np.flipud(z)).astype(np.uint8)).resize((157,157),Image.Resampling.NEAREST)
  a.paste(pic,(c*170+6,j*165+19))
Path('native-pair-final-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
a.save('native-pair-preview.jpg',quality=92,optimize=True)
with zipfile.ZipFile('preserved/Gravscope-Zenodo-UDS49028-native-pair.zip','w',compression=zipfile.ZIP_STORED) as z:
 for v in out:
  for x in v['cutouts']:
   p=Path('native-pair')/x['fits']
   z.write(p,p.name)
 z.write('native-pair-final-receipt.json','native-pair-final-receipt.json')
for x in out:
 print(x['filter'],x['parent_bytes_received'],[(p['shape'],p['valid_pixels'],p['coverage_pass'],[round(d,4) for d in p['native_pixel_scale_arcsec']]) for p in x['cutouts']])
