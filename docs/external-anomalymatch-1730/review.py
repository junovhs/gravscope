"""Match historical review IDs and display the external model's top 10, without rescoring."""
import csv,json,gzip,sys
from pathlib import Path
from glob import glob
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image,ImageDraw
history=json.load(gzip.open(sys.argv[1],'rt'))
print([(k,len(v['chosen']),list(v['chosen'][0])) for k,v in history['selection'].items()])
ids={str(row['id']) for v in history['selection'].values() for row in v['chosen']}
c=list(csv.DictReader(open('scored.csv')))
id0=lambda r:r['id'].rsplit('-',1)[-1][:-4]
print('Historical exact same-center overlap',len(ids),[id0(r) for r in c if r['group']=='2325-1216' and id0(r) in ids])
bands=['F115W','F150W','F277W','F444W']
out=Image.new('L',(4*148,10*165),color=15);d=ImageDraw.Draw(out)
for i,b in enumerate(bands):
 p=glob(sys.argv[2]+'/*'+b+'*sci.fits')[0]; h=fits.open(p,memmap=True)[0]; w=WCS(h.header)
 for j,r in enumerate(c[:10]):
  x,y=w.world_to_pixel_values(float(r['ra_deg']),float(r['dec_deg'])); x,y=int(np.rint(x)),int(np.rint(y)); a=h.data[y-60:y+60,x-60:x+60].copy()
  sky=np.median(a);noise=np.median(np.abs(a-sky))*1.4826
  arr=np.arcsinh(np.clip((a-sky)/noise,-3,25)/3); g=Image.fromarray(np.uint8(255*(arr-arr.min())/(arr.max()-arr.min()))[::-1]).resize((148,148),Image.Resampling.NEAREST)
  out.paste(g,(i*148,j*165));d.text((i*148+4,j*165+149),f'{j+1} {id0(r)} {b}',fill=240)
out.save('native-top-ten.jpg',quality=85)
