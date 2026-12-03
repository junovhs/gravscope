import csv,json,hashlib,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
rows={r['id']:r for r in csv.DictReader(open('in/anchors.csv'))}
order=['UDS-70629','DIMA-49028','UDS-136645','UDS-142042','UDS-60476','UDS-96334','UDS-82699','UDS-88619','UDS-126973','UDS-111893','RUBIES-UDS-29385']
bands='f090w f115w f150w f200w f277w f356w f410m f444w'.split()
def get(t):
 aid, group=t
 r=rows[aid]
 u='https://grizli-cutout.herokuapp.com/thumb?'+urlencode(dict(ra=r['ra'],dec=r['dec'],size='3.3',filters=','.join(b+'-clear' for b in bands[4*group:4*group+4]),output='fits_weight'))
 p=Path(f'in/{aid}-retry{group}.fits')
 cp=subprocess.run(['curl','-4LsS','--connect-timeout','10','--max-time','40','-w','%{http_code} %{size_download}','-o',str(p),u],capture_output=True,text=True)
 data=p.read_bytes() if p.exists() else b''
 ret=dict(id=aid,kind=f'retry{group}',url=u,http=cp.stdout,error=cp.stderr.strip(),sha256=hashlib.sha256(data).hexdigest() if data else None,preview=str(data[:80]))
 print(aid,group,cp.stdout,ret['preview'],flush=True)
 return ret
jobs=[(a,g) for a in order for g in [1,0]]
with ThreadPoolExecutor(4) as p,open('in/retry-receipts.jsonl','w') as f:
 for r in p.map(get,jobs):print(json.dumps(r),file=f,flush=True)
