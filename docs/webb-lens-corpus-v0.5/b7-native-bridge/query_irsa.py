"""Obtain official COSMOS-Web IRSA Science FITS subimage links for exact input coordinates."""
import urllib.request,urllib.parse, concurrent.futures as cf, json, xml.etree.ElementTree as ET
from pathlib import Path
base='https://irsa.ipac.caltech.edu/cgi-bin/Cutouts/nph-cutouts'
parameters=dict(mission='COSMOS',mode='PI',units='arcsec',sizeX='8',min_size='1',max_size='900',ntable_cutouts='1',cutouttbl1='cosmosweb')
targets={
'compact_b7':('COSJ100018+022138','B7',150.07693452226474,2.3607571280031108),
'double_b7':('COSJ095950+022057','B7',149.96143032013242,2.349411544212197)}

def get(k):
 _,tile,ra,dec=targets[k]; p=Path(k+'.xml');url=base+'?'+urllib.parse.urlencode({**parameters,'locstr':f'{ra:.11f} {dec:+.11f} eq'})
 if not p.exists():
  with urllib.request.urlopen(url,timeout=45) as r:
   assert r.status==200
   d=r.read(80001)
  assert len(d)<80001 and ET.fromstring(d).attrib.get('status')=='ok'
  p.write_bytes(d)
 doc=ET.parse(p); cuts=[x.text.strip() for x in doc.findall('./images/cutouts/fits')]
 return dict(key=k,request=url,science_fits=len(cuts),tile=tile,tile_nircam=[i.rsplit('/',1)[-1] for i in cuts if f'_{tile}_v0_8_sci.fits' in i])
if __name__=='__main__':
 with cf.ThreadPoolExecutor(max_workers=4) as pool:
  for result in pool.map(get,targets): print(json.dumps(result),flush=True)
