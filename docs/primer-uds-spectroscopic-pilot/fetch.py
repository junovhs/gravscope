import csv, json, hashlib, subprocess, io
from urllib.parse import urlencode
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
rows=list(csv.DictReader(open('in/anchors.csv')))
bands=','.join(x+'-clear' for x in 'f090w f115w f150w f200w f277w f356w f410m f444w'.split())
def get(t):
 r,k=t
 if k=='spec':
  endpoint='nirspec_extractions'
  query=dict(coords=r['ra']+','+r['dec'],size=10,output='csv')
  suf='csv'
 elif k in ['sci','wht']:
  endpoint='thumb'
  query=dict(ra=r['ra'],dec=r['dec'],size='5.2',filters=bands,output='fits' if k=='sci' else 'fits_weight')
  suf='fits'
 url='https://grizli-cutout.herokuapp.com/'+endpoint+'?'+urlencode(query)
 p=Path(f'in/{r["id"]}-{k}.{suf}')
 cp=subprocess.run(['curl','-4LsS','--retry','1','--connect-timeout','10','--max-time','32','-w','%{http_code} %{size_download}','-o',str(p),url],capture_output=True,text=True)
 data=p.read_bytes() if p.exists() else b''
 ret=dict(id=r['id'],kind=k,url=url,http=cp.stdout,error=cp.stderr.strip(),sha256=hashlib.sha256(data).hexdigest() if data else None,preview=str(data[:80]))
 print(r["id"],k,cp.stdout,cp.stderr.strip(),ret['preview'],flush=True)
 return ret
jobs=[(r,k) for k in ['spec','sci','wht'] for r in rows]
with ThreadPoolExecutor(8) as pool:
 with open('in/receipts.jsonl','w') as out:
  for result in pool.map(get,jobs):
   print(json.dumps(result),file=out,flush=True)
