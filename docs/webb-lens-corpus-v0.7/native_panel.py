from zipfile import ZipFile
import csv,io,json
import numpy as np
from PIL import Image,ImageDraw
ids=[129,139,156,166,207,230,259,290,304,311,336,388]
mi={int(a['review_id']):a for a in csv.DictReader(open('blind-map.csv'))}
sheets=[Image.new('RGB',(4*149,6*167),'#151920') for k in range(2)]
y,x=np.mgrid[:96,:96]; rad=np.hypot(x-47.5,y-47.5)
rng=(rad>=30)&(rad<43); central=(rad<8)
rec={}
with ZipFile('comparison.zip') as z:
 ds={t:np.load(io.BytesIO(z.read(t+'/aligned-science-and-masks.npz')),allow_pickle=False) for t in ('A7','B7','B4')}
 cache={t:{k:d[k] for k in ('ids','valid','sci')} for t,d in ds.items()}
 for j,r in enumerate(ids):
  row=mi[r]; d=cache[row['tile']]; select=np.flatnonzero(d['ids']==int(row['catalog_id']))
  assert select.size==1
  p=int(select[0]); assert d['valid'][p].all()
  draw=ImageDraw.Draw(sheets[j//6]);out=[]
  for i,(band,im) in enumerate(zip(('F115W','F150W','F277W','F444W'),d['sci'][p])):
   assert np.isfinite(im).all()
   sky=float(np.median(im[rng])); n=max(float(1.4826*np.median(np.abs(im[rng]-sky))),1e-7); core=float(np.max(im[central])-sky)
   bright=max(9*n,core*.32)
   u=np.arcsinh(np.maximum(im-sky,0)/(3*n))/np.arcsinh(bright/(3*n))
   pic=Image.fromarray(np.rint(255*np.clip(u,0,1)).astype('uint8')).resize((144,144),Image.Resampling.NEAREST)
   yy=(j%6)*167;xx=i*149
   sheets[j//6].paste(pic,(xx,yy));draw.text((xx+2,yy+147),f'{r:03} {band}',fill='white')
   out.append({'band':band,'sky':sky,'annulus_mad_sigma':n,'peak_subtracted':core,'display_white':bright})
  rec[r]=out
for k,im in enumerate(sheets):im.save(f'native-panel-{k+1}.jpg',quality=93)
open('native-panel-receipt.json','w').write(json.dumps(rec,indent=2)+'\n')
