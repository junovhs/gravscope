import json,urllib.parse,urllib.request,concurrent.futures
from pathlib import Path
def mast(q):
 u='https://mast.stsci.edu/api/v0/invoke?'+urllib.parse.urlencode(dict(request=json.dumps(q)))
 with urllib.request.urlopen(u,timeout=14) as r:return json.load(r)
obs=[f'hlsp_wide_jwst_nirspec_aegis-2019003492_{g}' for g in ('f170lp-g235h','f290lp-g395h','clear-prism')]
q=dict(service='Mast.Caom.Filtered',params=dict(columns='obsid,obs_id,s_ra,s_dec,proposal_id',filters=[{'paramName':'obs_id','values':obs}]),format='json',pagesize=50,page=1)
R=mast(q)
def products(o):
 k=dict(service='Mast.Caom.Products',params={'obsid':str(o['obsid'])},format='json',pagesize=100,page=1)
 p=mast(k)
 files=[{k:l.get(k) for k in ('productFilename','dataURI','size')} for l in p.get('data',[]) if 'spec1d.fits' in l.get('productFilename','')]
 for f in files:
  dest=Path(f['productFilename']);u='https://mast.stsci.edu/api/v0.1/Download/file?'+urllib.parse.urlencode({'uri':f['dataURI']})
  with urllib.request.urlopen(u,timeout=15) as r:content=r.read(5000000)
  assert len(content)<5000000
  dest.write_bytes(content)
 return dict(observation=o,files=files,query=k)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:
 ans=list(e.map(products,R.get('data',[])))
Path('wide_11597-products.json').write_text(json.dumps(dict(query=q,reply=R,products=ans),indent=2)+'\n')
print(ans)
