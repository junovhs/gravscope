import csv,json,hashlib,io,sys
import numpy as np
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
from astropy.coordinates import SkyCoord
from astropy.table import Table
ids=('1618','11853','1225','13113','3089','1203')
p=json.load(open('focused-native-receipt.json'))
points=[]
for i in ids:
 a=p[i]['center'];points.append((i,a['ra'],a['dec']))
def scan(data,keys):
 kx,ky,kid=keys
 def valid(x):
  try:return np.isfinite(float(x[kx])) and np.isfinite(float(x[ky]))
  except (KeyError,ValueError,TypeError):return False
 a=[x for x in data if valid(x)]
 pos=SkyCoord([float(q[kx]) for q in a],[float(q[ky]) for q in a],unit='deg')
 out=[]
 for i,x,y in points:
  sep=SkyCoord(x,y,unit='deg').separation(pos).arcsec;j=np.argmin(sep)
  out.append(dict(host=i,coords=[x,y],nearest=a[j][kid],separation_arcsec=float(sep[j]),within10=int(np.count_nonzero(sep<10)),searched_rows=len(a)))
 return out
u=Path(sys.argv[1]);e=Path(sys.argv[2])
result={'LensCat':scan(list(csv.DictReader(u.open())),('RA [deg]','DEC [deg]','name')),'LensCat_sha256':hashlib.sha256(u.read_bytes()).hexdigest()}
with ZipFile(e) as z:
 name=next(n for n in z.namelist() if n.endswith('.csv') and not n.startswith('__MACOSX'))
 result['ECLIPSE']=scan(list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig')))),('RA_obj','DEC_obj','Unique_Identifier'))
result['ECLIPSE_sha256']=hashlib.sha256(e.read_bytes()).hexdigest()
Path('candidate-catalog-crossmatch.json').write_text(json.dumps(result,indent=2)+'\n')
u=Path('foreground.fout')
q=next(j for j in E.parse('manifest.xml').findall('.//{*}Contents') if j.findtext('{*}Key').endswith('master_eazy.fout'))
assert u.stat().st_size==int(q.findtext('{*}Size'))
with u.open() as a:
 lines=a.readlines()
field=next(l.strip('# \n').split() for l in lines if l.startswith('#     id'))
table={int((rr:=l.split())[0]):{k:float(rr[field.index(k)]) for k in ('z','lmass','l68_lmass','u68_lmass','Av','chi2')} for l in lines if not l.startswith('#') and l.strip()}
out={'url':'https://beacon-jwst.s3.us-west-1.amazonaws.com/'+q.findtext('{*}Key'),'bytes':u.stat().st_size,'sha256':hashlib.sha256(u.read_bytes()).hexdigest(),'rows':len(table),'results':{i:table[int(i)] for i in ids}}
Path('foreground-stellar-mass.json').write_text(json.dumps(out,indent=2)+'\n')
for k,v in result.items():
 if isinstance(v,list):print(k,v)
print(out)
