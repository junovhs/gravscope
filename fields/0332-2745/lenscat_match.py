import csv,json,hashlib,io
import numpy as np
from pathlib import Path
from zipfile import ZipFile
from astropy.coordinates import SkyCoord
points=[('north',53.037733,-27.711667),('south',53.053307,-27.765392)]
def scan(a,keys):
 kx,ky,kid=keys
 def valid(r):
  try:return np.isfinite(float(r[kx])) and np.isfinite(float(r[ky]))
  except (KeyError,ValueError,TypeError):return False
 a=[r for r in a if valid(r)]
 z=SkyCoord([float(r[kx]) for r in a],[float(r[ky]) for r in a],unit='deg')
 out=[]
 for name,x,y in points:
  d=SkyCoord(x,y,unit='deg').separation(z).arcsec;i=np.argmin(d)
  r=a[i]
  out.append(dict(name=name,nearest=r[kid],nearest_arcsec=float(d[i]),nearest_coordinates=[r[kx],r[ky]],within10=int(np.count_nonzero(d<10)),searched_valid_rows=len(a),row=r))
 return out
u=Path('lenscat.csv')
out={'LensCat':scan(list(csv.DictReader(u.open())),('RA [deg]','DEC [deg]','name')),'LensCat_sha256':hashlib.sha256(u.read_bytes()).hexdigest()}
e=Path('eclipse.zip')
with ZipFile(e) as z:
 v=next(n for n in z.namelist() if n.endswith('.csv') and not n.startswith('__MACOSX'))
 out['ECLIPSE']=scan(list(csv.DictReader(io.StringIO(z.read(v).decode('utf-8-sig')))),('RA_obj','DEC_obj','Unique_Identifier'))
out['ECLIPSE_sha256']=hashlib.sha256(e.read_bytes()).hexdigest()
Path('known-lens-crossmatch.json').write_text(json.dumps(out,indent=2)+'\n')
for k in ['LensCat','ECLIPSE']:
 print(k,[(q['name'],q['within10'],q['nearest'],round(q['nearest_arcsec'],1),q['searched_valid_rows']) for q in out[k]])
