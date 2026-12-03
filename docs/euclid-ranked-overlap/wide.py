import json,urllib.parse,urllib.request,concurrent.futures as cf
from pathlib import Path
slices={'fornax':(47,58,-40,-31),'dorado':(61,73,-59,-49),'south':(40,80,-49,-41),'north':(145,238,59,73)}
common=[{'paramName':'obs_collection','values':['JWST']},{'paramName':'dataproduct_type','values':['image']},{'paramName':'instrument_name','values':['NIRCAM/IMAGE']},{'paramName':'dataRights','values':['PUBLIC']}]
def get(it):
 name,(r0,r1,d0,d1)=it
 filters=common+[{'paramName':k,'values':[{'min':str(a),'max':str(b)}]} for k,a,b in [('s_ra',r0,r1),('s_dec',d0,d1)]]
 q={'service':'Mast.Caom.Filtered','params':{'columns':'obs_id,obsid,s_ra,s_dec,s_region,dataproduct_type,calib_level,instrument_name,filters,dataRights,dataURL,t_obs_release,proposal_id','filters':filters},'format':'json','pagesize':5000,'page':1}
 b=urllib.parse.urlencode({'request':json.dumps(q)}).encode()
 Path(f'wide-{name}-request.json').write_text(json.dumps(q,indent=2))
 try:
  with urllib.request.urlopen(urllib.request.Request('https://mast.stsci.edu/api/v0/invoke',data=b),timeout=45) as f:
   raw=f.read(8_000_001)
  if len(raw)>8_000_000:raise RuntimeError('page exceeds cap')
  d=json.loads(raw)
  Path(f'wide-{name}-response.json').write_bytes(raw)
  print(name,d.get('status'),d.get('paging'),len(d.get('data',[])),d.get('msg'),flush=True)
 except Exception as e:print(name,repr(e),flush=True)
with cf.ThreadPoolExecutor(max_workers=4) as e: list(e.map(get,slices.items()))
