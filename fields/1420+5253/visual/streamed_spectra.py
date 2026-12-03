"""Coordinate crossmatch independent DAWN v4.4 parquet-equivalent CSV catalog rows."""
import csv,sys,math,json
from pathlib import Path
d=json.load(open('diagnostic.json'));spec=[]
for h,q in d.items():
 for id,coords in zip(q['ids'][1:]+[int(h)],q['coords']):
  ra,dec=map(float,coords.split());spec.append((id,ra,dec))
r=csv.DictReader(sys.stdin);u={i:[] for i,_,__ in spec};n=0
for v in r:
 try:ra,dec=float(v['ra']),float(v['dec'])
 except (KeyError,ValueError,TypeError):continue
 n+=1
 if not (214.87<ra<214.98 and 52.84<dec<52.95):continue
 for i,a,b in spec:
  R=math.pi/180
  c=math.sin((dec-b)*R/2)**2+math.cos(dec*R)*math.cos(b*R)*math.sin((ra-a)*R/2)**2
  sep=math.asin(math.sqrt(c))*2/R*3600
  if sep>15:continue
  u[i].append(dict(separation_arcsec=sep,**{k:v[k] for k in ('root','file','ra','dec','source_id','z_best','grade','z_grade','z','zfit','mode','filter','grating','pid') if k in v}))
meta=json.load(open('dawn-meta.json'))
f=next(x for x in meta['files'] if x['key']=='dja_msaexp_emission_lines_v4.4.csv.gz')
o=dict(source_url=f['links']['self'],archive_checksum=f['checksum'],rows=n,columns=r.fieldnames[:100],query_radius_arcsec=15,tight_identity_radius_arcsec=.5,matches={i:sorted(q,key=lambda x:x['separation_arcsec']) for i,q in u.items()})
Path('spectra-dawn-crossmatch.json').write_text(json.dumps(o,indent=2)+'\n')
print(n,[(i,[(q['separation_arcsec'],q.get('z_best'),q.get('grade'),q.get('file')) for q in v[:3]]) for i,v in o['matches'].items()])
