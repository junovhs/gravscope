import csv,io,json
from zipfile import ZipFile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
M=json.load(open('longwave-balance.json'))
D={int(r['review_id']):r for r in csv.DictReader(open('adjudication.csv'))}
ids={'ordinary':[],'lookalike':[]}
for i in sorted({m['review_id'] for p in M['positives'] for m in p['matches']}):
 d=D[i]
 if d['tile']=='A7' or d['first_pass']!=d['independent_pass']:continue
 if d['first_pass']=='provisional_ordinary':ids['ordinary'].append(i)
 if d['first_pass']=='lookalike_review':ids['lookalike'].append(i)
assert len(ids['ordinary'])==33 and len(ids['lookalike'])==14
bands=['F115W','F150W','F277W','F444W']
yy,xx=np.mgrid[:96,:96]; rad=np.hypot(xx-47.5,yy-47.5)*.06
core=rad<.36;ann=(rad>=1.6)&(rad<2.2)
with ZipFile('comparison.zip') as z:
 arr={}
 for t in ('B7','B4'):
  with np.load(io.BytesIO(z.read(t+'/aligned-science-and-masks.npz'))) as q:arr[t]=[q[k] for k in ('ids','sci','valid')]
 values={}
 for cat,l in ids.items():
  values[cat]={}
  for n in range(0,len(l),7):
   p=Image.new('RGB',(4*155,len(l[n:n+7])*172),'#161b25');draw=ImageDraw.Draw(p)
   for j,k in enumerate(l[n:n+7]):
    d=D[k];ind,sci,valid=arr[d['tile']]
    w=np.flatnonzero(ind==int(d['catalog_id']))
    assert w.size==1 and valid[w[0]].all()
    vals=[]
    for a,v in enumerate(sci[w[0]]):
     b=float(np.median(v[ann]));s=max(float(1.4826*np.median(np.abs(v[ann]-b))),1e-8);f=float(v[core].mean()-b);w0=max(9*s,float(np.max(v[core])-b)*.45)
     y=np.arcsinh(np.maximum(v-b,0)/(3*s))/np.arcsinh(w0/(3*s))
     y=np.uint8(np.clip(y,0,1)*255)
     p.paste(Image.fromarray(y).resize((149,149),Image.Resampling.NEAREST),(a*155+2,j*172))
     draw.text((a*155+2,j*172+150),f'{k} {bands[a]}',fill='white')
     vals.append([b,s,f,w0,9216])
    values[cat][k]=dict(tile=d['tile'],catalog=d['catalog_id'],bands=vals)
   p.save(f'matched-{cat}-{n//7+1}.jpg',quality=93)
Path('matched-native-values.json').write_text(json.dumps(values,indent=2)+'\n')
print(ids)
