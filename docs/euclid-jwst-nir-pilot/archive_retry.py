from astropy.io import fits
import archive_helper as r
import concurrent.futures as cf
from pathlib import Path
import json,urllib.parse,urllib.request
D=fits.getdata('beacon0959-master.fits')
P={str(i):[float(z['ra']),float(z['dec'])] for i in (3005,3012,3144,3114,4145,4289,4226) for z in D[D['id']==i]}
def check(it):
 k,t,p=it
 if t in ('mast','dawn'):return r.query(it)
 ra,dec=p
 Q=f"SELECT TOP 12 id,ra,dec,lp_zbest,lp_mass_med,lp_mass_med_min68,lp_mass_med_max68,DISTANCE(POINT('ICRS',ra,dec),POINT('ICRS',{ra},{dec})) AS dist_deg FROM {t} WHERE CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra},{dec},0.00025))=1 ORDER BY dist_deg"
 url='https://irsa.ipac.caltech.edu/TAP/sync?'+urllib.parse.urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',QUERY=Q))
 out=dict(target=k,archive=t,url=url)
 try:
  with urllib.request.urlopen(url,timeout=20) as f: body=f.read(120000);out['http_status']=f.status
  fn=f'{k}-{t}.csv'; Path(fn).write_bytes(body);out.update(bytes=len(body),filename=fn,sha256=r.digest(fn),first_lines=body.decode(errors='replace').splitlines()[:5])
 except Exception as exc:out.update(error=repr(exc))
 return out
with cf.ThreadPoolExecutor(6) as e:
 tasks=[(k,t,p) for k,p in [(k,P[k]) for k in ('3005','3012')] for t in ('mast','dawn') if k in ('3005','3012','3144','3114') or t in ('cosmos2020c','cosmos2020f')]
 ans=list(e.map(check,tasks))
Path('archive-retry-checks.json').write_text(json.dumps(ans,indent=2)+'\n')
for a in ans:print(a)
