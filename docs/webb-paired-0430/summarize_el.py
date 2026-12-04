import csv,json
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u
from PIL import Image,ImageDraw
F=Path('el-gordo-inputs.json');m=json.loads(F.read_text())
a={x['id']+'.png':x for x in m['inputs']};models=['long','short'] if m['paired_short_available'] else ['long']
out=[]; summaries={}
for b in models:
 p=Path(f'el-gordo-{b}-0430-scores.json')
 if not p.exists():raise ValueError(p)
 z=sorted(((Path(x['filename']).name,x['score']) for x in json.loads(p.read_text())),key=lambda r:(-r[1],r[0]))
 assert set(dict(z))==set(a) and len(z)==len(a)==12
 part=[{'representation':b,'rank':i,'file':k,'score':v,'role':a[k]['role'],'ra_deg':a[k]['ra'],'dec_deg':a[k]['dec'],
        'z':a[k]['z'],'png_sha256':a[k]['renders'][b]['sha256']} for i,(k,v) in enumerate(z,1)]
 out.extend(part)
 known=next(x for x in part if x['role']=='published_positive')
 comparison=max(x['score'] for x in part if x['role']!='published_positive')
 summaries[b]={'known_rank':known['rank'],'known_score':known['score'],'best_comparison_score':comparison,'known_minus_best_comparison':known['score']-comparison}
q=Path('el-gordo-matched-scores.csv')
with q.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
train=[x for x in json.load(open('../external-1730/manifest.json'))['items'] if x['role']=='train']
c=SkyCoord([r['ra'] for r in train]*u.deg,[r['dec'] for r in train]*u.deg)
coord=SkyCoord(m['inputs'][0]['ra']*u.deg,m['inputs'][0]['dec']*u.deg)
n=float(coord.separation(c).deg.min())
z={'known':summaries,'n':len(a),'nearest_local_training_deg':n,
 'reference_aperture_f444_surfacebrightness_ratio_range':[min(u['ap_f444_sum_surfacebrightness']/m['inputs'][0]['ap_f444_sum_surfacebrightness'] for u in m['inputs'][1:]),max(u['ap_f444_sum_surfacebrightness']/m['inputs'][0]['ap_f444_sum_surfacebrightness'] for u in m['inputs'][1:])]}
Path('el-gordo-result.json').write_text(json.dumps(z,indent=2)+'\n');print(json.dumps(z,indent=2))
names=[x['id']+'.png' for x in m['inputs']]
img=Image.new('RGB',(6*250,2*147),(13,15,25));d=ImageDraw.Draw(img)
for i,k in enumerate(names):
 x=i%6*250;y=i//6*147
 for j,b in enumerate(models):
  g=Image.open(Path(f'el-{b}')/k);img.paste(g.resize((121,121)),(x+2+j*124,y+2))
 d.text((x+3,y+126),k.removesuffix('.png'),fill='white')
img.save('el-gordo-paired.jpg',quality=90,optimize=True)
