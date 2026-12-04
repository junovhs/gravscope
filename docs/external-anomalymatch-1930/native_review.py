import csv,json, numpy as np
from pathlib import Path
from astropy.io import fits
from PIL import Image,ImageDraw
S=json.load(open('summary.json')); R=S['model_summaries']['solo-250-regression']['budget_rows']
ids=[next(iter(x)) for x in R]+['SPT0418-47']
I=Image.new('L',(620,6*171),11)
d=ImageDraw.Draw(I)
for i,id in enumerate(ids):
 with fits.open('fits/'+id+'.fits') as f:
  for j,b in enumerate(['F115W','F150W','F277W','F444W']):
   h=next(h for h in f if h.header.get('FILTER','').startswith(b) and h.header.get('EXTVER')=='SCI')
   a=h.data; yy,xx=np.array(a.shape)//2; im=np.asarray(a[yy-42:yy+42,xx-42:xx+42],float)
   lo,q=np.nanpercentile(im,[10,99.4]); mid=lo+(q-lo)/11
   z=np.arcsinh(np.clip((im-lo)/(mid-lo),0,11))/np.arcsinh(11)
   D=Image.fromarray(np.uint8(255*z[::-1])).resize((155,154),Image.Resampling.NEAREST)
   I.paste(D,(155*j,171*i));d.text((155*j+3,171*i+155),f'{id} {b}',fill=250)
I.save('native-review.jpg',quality=88)
