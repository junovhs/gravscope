import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
def mast(params):
 url='https://mast.stsci.edu/api/v0/invoke?'+urlencode({'request':json.dumps(params)})
 with urlopen(url,timeout=25) as r:out=json.load(r)
 return url,out
rq={'service':'Mast.Caom.Filtered','params':{'columns':'obs_id,obsid,s_ra,s_dec,filters,obs_collection','filters':[{'paramName':'obs_collection','values':['HLSP']},{'paramName':'obs_id','values':['hlsp_beacon_beacon-1420+5252','hlsp_beacon_beacon-1420+5253']}]},'format':'json','pagesize':100,'page':1}
try:
 u,rows=mast(rq);a=dict(cone_url=u,reply=rows)
 for row in rows.get('data',[]):
  obsid=row.get('obsid') or row.get('obsID')
  q={'service':'Mast.Caom.Products','params':{'obsid':str(obsid)},'format':'json','pagesize':200,'page':1}
  v,d=mast(q);a[str(obsid)]=dict(url=v,status=d.get('status'),
    products=[{k:x[k] for k in ('productFilename','dataURI','size','filters') if k in x} for x in d.get('data',[])])
except Exception as e:a=dict(failed=str(e))
Path('mast-products.json').write_text(json.dumps(a,indent=2)+'\n')
print(a.get('reply',a))
