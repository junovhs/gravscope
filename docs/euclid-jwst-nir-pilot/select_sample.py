# Execute selection before opening any new images.
import csv, json, numpy as np, math
from urllib.request import urlopen
from urllib.parse import urlencode
from pathlib import Path
C=(149.831385,1.980043)
spec=Path('/tmp/lens/euclid/cosmos-deepmode.adql').read_text()
spec=spec.replace('TOP 150','TOP 3000').replace('))=1','))=1 ORDER BY object_id')
url='https://irsa.ipac.caltech.edu/TAP/sync?'+urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',QUERY=spec))
Path('cosmos-tap.adql').write_text(spec)
Path('cosmos-tap.url').write_text(url+'\n')
if Path('cosmos-tap.csv').exists():r=Path('cosmos-tap.csv').read_bytes()
else:
 with urlopen(url,timeout=26) as u:r=u.read(1_500_001)
if len(r)>1_500_000 or not r.startswith(b'object_id,tileid,'):raise RuntimeError(r[:200])
Path('cosmos-tap.csv').write_bytes(r)
D=list(csv.DictReader(r.decode().splitlines()))
print('count',len(D),flush=True)
def get(r,c):
 try:return float(r[c])
 except (TypeError,ValueError):return float('nan')
def sn(r,b):
 f,e=get(r,f'flux_{b}_3fwhm_aper'),get(r,f'fluxerr_{b}_3fwhm_aper')
 return f/e if e>0 else float('nan')
def off(a,b):return math.hypot((float(a['ra'])-float(b['ra']))*math.cos(math.radians(C[1])),float(a['dec'])-float(b['dec']))*3600
clean=[p for p in D if p['det_quality_flag']=='0' and p['tileid']=='101542816']
fg=[p for p in clean if p['vis_det']=='1' and sn(p,'vis')>=10 and get(p,'segmentation_area')>=30]
def choose(subset):
 L=[]
 for p in subset:
  n=[(off(p,f),f['object_id'],f) for f in fg if f['object_id']!=p['object_id']]
  n.sort(key=lambda x:x[:2]); n=[x for x in n if .24<=x[0]<=2.4]
  if not n:continue
  sep,_,h=n[0]
  L.append(dict(source=p,host=h,sep=sep,snH=sn(p,'h'),snVIS=sn(p,'vis')))
 return sorted(L,key=lambda d:(-d['snH'],d['sep'],d['source']['object_id']))
red0=[p for p in clean if p['vis_det']=='0' and sn(p,'h')>=5]
red=choose(red0)
optical=choose(p for p in clean if p['vis_det']=='1' and sn(p,'h')>=5)
controls=[]
for p in red[:12]:
 used={x[k]['object_id'] for x in controls for k in ('source','host')}
 available=[q for q in optical if q['source']['object_id'] not in used and q['host']['object_id'] not in used and q['source']['object_id']!=p['host']['object_id']]
 if available:
  controls.append(min(available,key=lambda q:(abs(math.log(p['snH']/q['snH']))+abs(math.log(p['sep']/q['sep'])),q['source']['object_id'])))
out={'ADQL_rows':len(D),'chosen_tile':101542816,'clean':len(clean),'potential_FOREGROUND_count':len(fg),'NIR_only_Hsn_ge5':len(red0),'NIR_with_bright_neighbor':len(red),'VIS_with_bright_neighbor':len(optical),'budget_NIR':12,'red':red[:12],'controls':controls}
Path('sample.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k not in ('red','controls')},flush=True)
