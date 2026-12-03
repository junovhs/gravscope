"""Bounded public indexed spectra checks, never a redshift assignment."""
import csv,json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
D=json.load(open('diagnostic.json'))
q=[(i,ra,dec) for host in ('4982','11597','1455','9700') for i,(ra,dec) in zip(D[host]['ids'][1:]+[int(host)],map(str.split,D[host]['coords']))]
q=[(i,float(a),float(b)) for i,a,b in q]
def dawn(x):
 i,a,b=x;u='https://grizli-cutout.herokuapp.com/nirspec_extractions?'+urlencode({'coords':f'{a:.8f},{b:.8f}','size':6,'output':'csv'})
 try:
  with urlopen(u,timeout=14) as r:
   t=r.read(1000001).decode(); assert len(t)<=1000000
  if not t.startswith(('Nothing found for','root,file,')):raise ValueError('Unrecognized response')
  rows=list(csv.DictReader(t.splitlines())) if not t.startswith('Nothing found for') else []
  return dict(id=i,url=u,rows=rows)
 except Exception as e:return dict(id=i,url=u,error=repr(e))
def mast(x):
 i,a,b=x
 p={'service':'Mast.Caom.Filtered.Position','params':{'columns':'obs_id,obs_collection,dataproduct_type,s_ra,s_dec,proposal_id,instrument_name','filters':[{'paramName':'dataproduct_type','values':['spectrum']}],'position':f'{a}, {b}, {15/3600}'},'format':'json','pagesize':500,'page':1}
 req=Request('https://mast.stsci.edu/api/v0/invoke?'+urlencode({'request':json.dumps(p)}))
 try:
  with urlopen(req,timeout=18) as r:
   t=r.read(2000001);assert len(t)<=2000000;z=json.loads(t)
  return dict(id=i,query=p,status=z.get('status'),rows=z.get('data'),error=z.get('msg'))
 except Exception as e:return dict(id=i,query=p,error=repr(e))
with ThreadPoolExecutor(6) as e:
 o={f.__name__:list(e.map(f,q)) for f in (dawn,mast)}
Path('candidate-archive-checks.json').write_text(json.dumps(o,indent=2)+'\n')
for k,v in o.items():print(k,[(a['id'],a.get('status'),None if a.get('rows') is None else len(a['rows']),a.get('error')) for a in v])
