import csv,json
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from astropy.coordinates import SkyCoord
from helpers_only import sha
ref=json.loads(Path('pilot-frozen.json').read_text());data={r['filename']:r for r in ref['inputs']}
sc=json.loads(Path('spt0418-pilot-0630-scores.json').read_text())
assert len(sc)==len(data)+1
out=[];bench=None;ik=0
for overall,r in enumerate(sc,1):
 f=Path(r['filename']).name
 if f.startswith('benchmark-'):
  bench={'rank_1_based':overall,'score':r['score'],'filename':f}
  continue
 k=data[f]; assert sha(Path('pilot')/f)==k['sha256'];ik+=1
 out.append(k|{'rank_new':ik,'rank_overall':overall,'score':r['score']})
def catalog(path,k1,k2,k3):
 raw=list(csv.DictReader(Path(path).open()))
 def finite(r):
  try:return np.isfinite(float(r[k2])) and np.isfinite(float(r[k3]))
  except (ValueError,TypeError,KeyError):return False
 raw=[r for r in raw if finite(r)]
 c=SkyCoord([float(r[k2]) for r in raw],[float(r[k3]) for r in raw],unit='deg')
 ms=[]
 for r in out[:8]:
  p=SkyCoord(r['ra_deg'],r['dec_deg'],unit='deg');a=p.separation(c).arcsec;i=int(np.argmin(a));ms.append({'id':r['catalog_id'],'within_10arcsec':int((a<=10).sum()),'closest':raw[i][k1],'closest_arcsec':float(a[i])})
 return {'rows':len(c),'sha256':sha(path),'matches':ms}
matches={'LensCat':catalog('../gravscope-0015-archive/LensCat.csv','name','RA [deg]','DEC [deg]'),
         'ECLIPSE':catalog('../gravscope-0015-archive/eclipse.csv','Unique_Identifier','RA_obj','DEC_obj')}
Path('pilot-catalog-crossmatch.json').write_text(json.dumps(matches,indent=2)+'\n')
with open('pilot-scores.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
sheet=Image.new('RGB',(4*163,2*187),(13,17,28));d=ImageDraw.Draw(sheet)
for i,r in enumerate(out[:8]):
 y,x=divmod(i,4); x*=163;y*=187
 sheet.paste(Image.open(Path('pilot')/r['filename']).resize((152,152)),(x+4,y+4))
 d.text((x+5,y+158),f"#{i+1} {r['catalog_id']} {r['score']:.3f}",fill='white')
sheet.save('pilot-review.jpg',quality=88)
print('a0',bench,'new',len(out),[(r['catalog_id'],r['score']) for r in out[:8]],'matches',[(k,x['rows'],sum(y['within_10arcsec'] for y in x['matches'])) for k,x in matches.items()])
Path('pilot-result.json').write_text(json.dumps({'known':bench,'top_8_new':out[:8]},indent=2)+'\n')
