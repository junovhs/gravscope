"""Obtain official COSMOS-Web IRSA Science FITS subimage links for exact input coordinates."""
import urllib.request,urllib.parse, concurrent.futures as cf, json, xml.etree.ElementTree as ET
from pathlib import Path
base='https://irsa.ipac.caltech.edu/cgi-bin/Cutouts/nph-cutouts'
parameters=dict(mission='COSMOS',mode='PI',units='arcsec',sizeX='8',min_size='1',max_size='900',ntable_cutouts='1',cutouttbl1='cosmosweb')
targets={
'red':('COSJ095920+015851','A7',149.833887486,1.980927007),
'seam':('COSJ095917+015424','A7',149.821462195,1.906873033),
'ordinary':('comparison-32','A7',149.8554684932,1.9135962259),
'secondary':('COSJ100012+022015','B7',150.052588227,2.337706469),
'extended':('COSJ095955+021900','B7',149.983162054,2.316880570),
'b4':('COSJ100121+022740','B4',150.341363020,2.461297053),
'ordinary37':('comparison-37','A7',149.8963235609,1.9436786700),
'ordinary25':('v0.3 comparison-25','A7',149.95604925823056,1.903844073464659)}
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
