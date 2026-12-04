import csv,io,json
from zipfile import ZipFile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ids=[395,227,338,151,249]
r={int(row['review_id']):row for row in csv.DictReader(open('blind-map.csv'))}
band=['F115W','F150W','F277W','F444W']
yy,xx=np.mgrid[:96,:96]; rad=np.hypot(xx-47.5,yy-47.5)*.06
core=rad<.36; ann=(rad>=1.6)&(rad<2.2)
def diag(x):
 b=float(np.median(x[ann]));sd=float(1.4826*np.median(np.abs(x[ann]-b)));d=float(x[core].mean()-b);return b,max(sd,1e-7),d
with ZipFile('comparison.zip') as z:
 a=np.load(io.BytesIO(z.read('A7/aligned-science-and-masks.npz')))
 catalog,sci,valid = [a[u] for u in ('ids','sci','valid')]
 p=Image.new('RGB',(4*171,5*192),'#141925'); dr=ImageDraw.Draw(p); rec={}
 for j,k in enumerate(ids):
  m=r[k]; assert m['tile']=='A7'
  pix=np.flatnonzero(catalog==int(m['catalog_id']));assert pix.size==1
  v=sci[pix[0]];mask=valid[pix[0]];assert v.shape==(4,96,96) and mask.all() and np.isfinite(v).all()
  vals=[]
  for i,z in enumerate(v):
   b,s,d=diag(z);white=max(9*s,float(np.max(z[core])-b)*.45)
   t=np.arcsinh(np.maximum(z-b,0)/(3*s))/np.arcsinh(white/(3*s))
   dr.text((i*171+3,j*192+164),f'{k} {band[i]}',fill='white')
   img=Image.fromarray(np.uint8(np.clip(t,0,1)*255)).resize((160,160),Image.Resampling.NEAREST);p.paste(img,(i*171+3,j*192+2))
   vals.append(dict(band=band[i],local_background=b,annular_pixel_mad=s,core=d,display_white=white,valid=int(mask[i].sum())))
  rec[k]=dict(catalog_id=m['catalog_id'],bands=vals)
p.save('A7-native-adjudication-preview.jpg',quality=94)
Path('A7-native-adjudication-receipt.json').write_text(json.dumps(rec,indent=2)+'\n')

