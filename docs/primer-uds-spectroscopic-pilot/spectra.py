import csv,subprocess,concurrent.futures,hashlib,json
from pathlib import Path
jobs=[]
keys={'39987','70629','136645','159340','89601','89251','29385'}
for a in ['UDS-70629','UDS-136645','UDS-89601','RUBIES-UDS-29385']:
 p=Path(f'in/{a}-spec.csv')
 for r in csv.DictReader(p.open()):
  if r['srcid'] not in keys or r['grating']!='PRISM_CLEAR':continue
  jobs.append((a,r))
def get(row):
 a,r=row
 url=f'https://s3.amazonaws.com/msaexp-nirspec/extractions/{r["root"]}/{r["file"]}'
 p=Path('in')/r['file']
 cp=subprocess.run(['curl','-4LsSf','--connect-timeout','10','--max-time','35','-o',str(p),url],capture_output=True,text=True)
 if cp.returncode: return dict(anchor=a,url=url,error=cp.stderr)
 return dict(anchor=a,url=url,file=r['file'],sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size,srcid=r['srcid'],z=r['z'])
with concurrent.futures.ThreadPoolExecutor(6) as ex:
 ret=list(ex.map(get,jobs))
Path('out/spectrum-receipts.json').write_text(json.dumps(ret,indent=2)+'\n')
for r in ret:print(r)
