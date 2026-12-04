"""Display images selected only by external inference's recorded top-ten budget."""
import csv,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from audit_native import BANDS,load,count

p=Path('canucs-exploratory-2330-scores.json')
r=json.loads(p.read_text());manifest={d["filename"]:d for d in json.load(open('canucs-fixed-review.json'))['inputs']}
assert len(r)==len(manifest)
rows=[]
for i,x in enumerate(r,1):
 f=Path(x['filename']).name; meta=manifest[f]
 rows.append(dict(rank=i,filename=f,score=x["score"],**{k:v for k,v in meta.items() if k!="filename"}))
with open('canucs-exploratory-scores.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
q=rows[:10];maps={b:[load(b,k) for k in ('sci','rms')] for b in BANDS}
for start in range(0,len(q),5):
 sel=q[start:start+5];cell=146;im=Image.new("RGB",(cell*5,(cell+18)*len(sel)),(12,13,19));d=ImageDraw.Draw(im)
 for row,x in enumerate(sel):
  y=(cell+18)*row
  p=Path('canucs-test')/x['filename']
  im.paste(Image.open(p).convert('RGB').resize((cell-6,cell-6)),(2,y+2))
  d.text((3,y+cell),f"{x['rank']:02d} {x['source']} {x['score']:.3f}",fill=(241,245,247))
  for j,b in enumerate(BANDS,1):
   (_,_,s,sw,_),(_,_,w,rw,_)=maps[b]
   _,a=count(x,b,'square',x['ra_icrs_deg'],x['dec_icrs_deg'],s,w,sw,rw)
   q0,q1=np.percentile(a,(4,99.7));v=np.arcsinh(7*np.clip((a-q0)/max(1e-15,q1-q0),0,1))/np.arcsinh(7)
   f=Image.fromarray(np.rint(255*v[::-1]).astype(np.uint8)).convert('RGB').resize((cell-6,cell-6))
   im.paste(f,(j*cell+2,y+2));d.text((j*cell+3,y+cell),b.upper(),fill=(241,245,247))
 im.save(f"canucs-top-{start//5+1}.jpg",quality=92,optimize=True)
print(json.dumps(rows[:10],indent=2))
