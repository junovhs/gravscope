import json, urllib.parse,urllib.request,concurrent.futures as cf, re
from pathlib import Path
from astropy.coordinates import SkyCoord
import astropy.units as u
positions={'MACS1149-GGL1':(177.4028221,22.4366292),'MACS0329-GGL1':(52.4201304,-2.2216321),'RXJ2129-GGL1':(322.4287798,.1080707)}
URL='https://mast.stsci.edu/api/v0/invoke'
def call(service,params):
 req=dict(service=service,params=params,format='json',pagesize=1500,page=1)
 with urllib.request.urlopen(URL,data=urllib.parse.urlencode({'request':json.dumps(req)}).encode(),timeout=35) as r:return json.load(r)
def probe(item):
 name,(ra,dec)=item
 import numpy as np
 try:
  # Radius one arcmin; returned polygons provide geometry, not individual SCI/WHT support.
  r=call('Mast.Caom.Cone',dict(ra=ra,dec=dec,radius=60/3600))
  raw=r.get('data',[])
  best=[]
  for x in raw:
   if str(x.get('obs_collection')).upper()!='JWST' or x.get('instrument_name')!='NIRCAM/IMAGE' or x.get('calib_level')!=3:continue
   pol=x.get('s_region') or ''
   best.append({k:x.get(k) for k in ('obsid','obs_id','target_name','filters','t_obs_release','s_region','dataURL','proposal_id')})
  print(name,r.get('status'),len(raw),len(best),[(x['obs_id'],x['filters']) for x in best],flush=True)
  return name,dict(status=r.get('status'),total=len(raw),nrc_level3=best)
 except Exception as e:
  print(name,repr(e),flush=True);return name,dict(error=repr(e))
with cf.ThreadPoolExecutor(max_workers=3) as p:
 out=dict(p.map(probe,positions.items()))
Path('mast-metadata.json').write_text(json.dumps(out,indent=2)+'\n')
