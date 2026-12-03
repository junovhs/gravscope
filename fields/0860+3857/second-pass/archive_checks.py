"""Bounded public indexed spectra checks, never a redshift assignment."""
import csv,json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
D=json.load(open("run/focused.json"))
I={12539,12861,12852,2694,2971}
q=list({int(n["id"]):(int(n["id"]),n["ra"],n["dec"]) for x in D for n in x["neighbors"] if int(n["id"]) in I}.values())
def dawn(x):
 i,a,b=x;u='https://grizli-cutout.herokuapp.com/nirspec_extractions?'+urlencode({'coords':f'{a:.8f},{b:.8f}','size':12,'output':'csv'})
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
Path('repo-export/candidate-archive-checks.json').write_text(json.dumps(o,indent=2)+'\n')
for k,v in o.items():print(k,[(a['id'],a.get('status'),None if a.get('rows') is None else len(a['rows']),a.get('error')) for a in v])
