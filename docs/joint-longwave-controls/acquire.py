from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.parse import urlencode
from pathlib import Path
import csv,json,math,hashlib,sys
f=lambda v:float(v)
def sep(r):
 return 3600*math.hypot((f(r['ra'])-150.100104)*.9992,f(r['dec'])-2.297094)
rows=sorted(csv.DictReader(open('esa.csv')),key=sep)
sample=[]
for r in rows:
 if 18.3<=f(r['phot_g_mean_mag'])<=20.8 and sep(r)>10:
  sample.append(dict(label=r['source_id'],type='Gaia-star',refRA=f(r['ra']),refDEC=f(r['dec']),
      ra=f(r['ra'])+f(r['pmra'])*8.5/(3.6e6*.9992),dec=f(r['dec'])+f(r['pmdec'])*8.5/3.6e6,mag=f(r['phot_g_mean_mag'])))
 if len(sample)>=12:break
if Path('neighbors.csv').exists():
 try:
  cs=sorted(csv.DictReader(open('neighbors.csv')),key=sep);gs=[p for p in cs if sep(p)>12][:8]
  sample+=[dict(label=str(p['id']),type='galaxy-comparison',ra=f(p['ra']),dec=f(p['dec']),redshift=f(p['lp_zbest']),logmass=f(p['lp_mass_med'])) for p in gs]
 except Exception:pass
def one(t):
 row,b=t; lab=row['label'];siz=4 if row['type']=='Gaia-star' else 6
 p=Path('cuts',f'{row["type"]}-{lab}-{b}.fits');p.parent.mkdir(exist_ok=True)
 u='https://grizli-cutout.herokuapp.com/thumb?'+urlencode(dict(output='fits_weight',ra=f"{row['ra']:.8f}",dec=f"{row['dec']:.8f}",size=siz,filters=b+'-clear'))
 rec=dict(row,band=b,url=u,path=str(p))
 for attempt in range(2):
  try:
   if p.exists():d=p.read_bytes()
   else:
    with urlopen(u,timeout=19) as r:d=r.read(1_250_001)
   if len(d)>1250000 or not d.startswith(b'SIMPLE') or len(d)%2880:raise ValueError('invalid FITS size/type')
   p.write_bytes(d);rec.update(sha256=hashlib.sha256(d).hexdigest(),bytes=len(d));rec.pop('error',None);break
  except Exception as e:rec['error']=repr(e)
 return rec
with ThreadPoolExecutor(10) as x:r=list(x.map(one,[(r,b) for r in sample for b in ('f277w','f356w')]))
Path('downloads.json').write_text(json.dumps(r,indent=2))
print(len(sample),len(r),sum('sha256' in q for q in r),[q for q in r if 'error' in q][:3])
