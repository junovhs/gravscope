"""Scoped archive lens catalog matches; a non-match is not a novelty decision."""
import argparse,csv,hashlib,io,json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from astropy.coordinates import SkyCoord
p=argparse.ArgumentParser()
p.add_argument('selection',type=Path);p.add_argument('lenscat',type=Path);p.add_argument('eclipse',type=Path);p.add_argument('q1',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
s=json.loads(a.selection.read_text())['selected']
points={r[k]['id']:r[k] for r in s for k in ('src','deflector')}
def scan(file,rows, keys, url):
 kx,ky,kid=keys
 def valid(r):
  try:return np.isfinite(float(r[kx])) and np.isfinite(float(r[ky]))
  except (KeyError,ValueError,TypeError):return False
 rows=[r for r in rows if valid(r)]
 sky=SkyCoord([float(r[kx]) for r in rows],[float(r[ky]) for r in rows],unit='deg')
 o=[]
 for n,r in points.items():
  q=SkyCoord(r['ra'],r['dec'],unit='deg').separation(sky).arcsec;i=np.argmin(q);b=rows[i]
  o.append(dict(id=n,nearest_id=b[kid],nearest_arcsec=float(q[i]),nearest_coords=[float(b[kx]),float(b[ky])],
        within_5_count=int(np.count_nonzero(q<=5))))
 digest=lambda file:hashlib.sha256(file.read_bytes()).hexdigest()
 return dict(source=url,source_sha256=digest(file),valid_rows=len(rows),matches=o)
with ZipFile(a.eclipse) as z:
 name=next(q for q in z.namelist() if q.endswith('.csv') and not q.startswith('__MACOSX'))
 eclipse=list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig'))))
e=scan(a.eclipse,eclipse,('RA_obj','DEC_obj','Unique_Identifier'),'https://zenodo.org/records/19654904')
l=scan(a.lenscat,list(csv.DictReader(a.lenscat.open())),('RA [deg]','DEC [deg]','name'),'https://github.com/lenscat/lenscat')
q=scan(a.q1,list(csv.DictReader(a.q1.open())),('right_ascension','declination','id_str'),'https://zenodo.org/records/15025832')
output=dict(catalogs={'ECLIPSE':e,'LensCat':l,'EuclidQ1':q},unique_endpoint_ids=len(points))
a.output.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
for name,r in output['catalogs'].items():
 print(name,r['valid_rows'],len(r['matches']),sum(x['within_5_count'] for x in r['matches']),min(x['nearest_arcsec'] for x in r['matches']))
