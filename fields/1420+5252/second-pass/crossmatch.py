from pathlib import Path
import csv,json,hashlib,warnings, math
from astropy.io import fits
from astropy.coordinates import SkyCoord
from urllib.parse import urlencode
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings('ignore')
F=Path('field'); R=Path('run')
c=fits.getdata(next(F.glob('*master.fits')),1)
targets=[10586,10606,10274,9774,10296,11119,11529,11933,9579,7298,7386,2768,2797]
t={int(a['id']):(float(a['ra']),float(a['dec'])) for a in c if int(a['id']) in targets}
def q(i):
 a,b=t[i]
 u='https://grizli-cutout.herokuapp.com/nirspec_extractions?'+urlencode({'coords':f'{a:.8f},{b:.8f}','size':2,'output':'csv'})
 try:
  with urlopen(u,timeout=18) as f:s=f.read(1000000).decode()
  if not s.startswith(('Nothing found for','root,file,')):raise ValueError('Unrecognized response')
  rows=[] if s.startswith('Nothing') else list(csv.DictReader(s.splitlines()))
  v=SkyCoord(a,b,unit='deg')
  for e in rows:
   e['sep_arcsec']=float(v.separation(SkyCoord(float(e['ra']),float(e['dec']),unit='deg')).arcsec)
  return dict(id=i,url=u,complete=True,rows=rows)
 except Exception as e:return dict(id=i,url=u,complete=False,error=str(e))
def cat(name,p):
 with p.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
 lines=list(csv.DictReader(p.open()))
 def coords(v):
  for x,y in [('RA [deg]','DEC [deg]'),('ra','dec'),('RA','DEC'),('RA_obj','DEC_obj')]:
   if x in v and y in v:
    return float(v[x]),float(v[y])
 rows=[]
 for v in lines:
  try:
   g=coords(v)
   if g is not None and all(math.isfinite(a) for a in g) and -90<=g[1]<=90:rows.append((g,v))
  except (ValueError,TypeError):continue
 if not rows:raise ValueError("No usable rows")
 sky=SkyCoord(*map(list,zip(*(a for a,_ in rows))),unit='deg')
 out=[]
 for i,(a,b) in t.items():
  d=SkyCoord(a,b,unit='deg').separation(sky).arcsec;j=int(d.argmin())
  out.append(dict(id=i,within_5arcsec=int((d<=5).sum()),within_10arcsec=int((d<=10).sum()),nearest_arcsec=float(d[j]),nearest_row=rows[j][1]))
 return dict(catalog=name,rows=len(rows),sha256=sha,matches=out)
if (R/'crossmatches.json').exists():r=json.load(open(R/'crossmatches.json'))['dawn']
else:
 with ThreadPoolExecutor(8) as e:r=list(e.map(q,targets))
rr={}
for k,p in [('LensCat',Path('/tmp/lens/agent-egs-next/lenscat.csv')),('Euclid ECLIPSE',Path('../gravscope-agent-euclid-rank/eclipse.csv'))]:
 try:rr[k]=cat(k,p)
 except Exception as ex:rr[k]=dict(error=str(ex))
(R/'crossmatches.json').write_text(json.dumps(dict(dawn=r,known_lenses=rr),indent=2)+'\n')
for q in r:
 print(q['id'],q.get('complete'),[(round(v['sep_arcsec'],3),v['z'],v['grade']) for v in q.get('rows',[]) if v['sep_arcsec']<.35 and v['z']],q.get('error'))
print({k: (v.get('rows'), [q['id'] for q in v.get('matches',[]) if q['within_10arcsec']]) for k,v in rr.items()})
