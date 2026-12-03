import json,urllib.parse,urllib.request,concurrent.futures as cf
from pathlib import Path
programs={2514:'PANORAMIC',3990:'BEACON'}
def batch(program):
 total=0
 filters=[{'paramName':'obs_collection','values':['JWST']},{'paramName':'proposal_id','values':[str(program)]},{'paramName':'dataproduct_type','values':['image']}]
 p=1;out=[]
 while p<=8:
  q={'service':'Mast.Caom.Filtered','params':{'columns':'obs_id,obsid,s_ra,s_dec,s_region,dataproduct_type,calib_level,instrument_name,filters,dataRights,dataURL,t_obs_release','filters':filters},'format':'json','pagesize':15000,'page':p}
  b=urllib.parse.urlencode({'request':json.dumps(q)}).encode()
  Path(f'slice-{program}-{p}-request.json').write_text(json.dumps(q,indent=2))
  try:
   with urllib.request.urlopen(urllib.request.Request('https://mast.stsci.edu/api/v0/invoke',data=b),timeout=35) as f:
    raw=f.read(10_000_001)
    if len(raw)>10_000_000: raise RuntimeError('page exceeds cap')
    z=json.loads(raw)
   Path(f'slice-{program}-{p}-response.json').write_bytes(raw)
   print(program,p,z.get('status'),z.get('paging'),len(z.get('data',[])),flush=True)
   if z.get('status')!='COMPLETE':break
   out+=z.get('data',[])
   if len(z.get('data',[]))<15000 or p>=z.get('paging',{}).get('pagesFiltered',8):break
  except Exception as e:print(program,p,repr(e),flush=True);break
  p+=1
 return program,out
with cf.ThreadPoolExecutor(max_workers=2) as e:
 for p,q in e.map(batch,programs):
  Path(f'slice-{p}.json').write_text(json.dumps(q,indent=1))
