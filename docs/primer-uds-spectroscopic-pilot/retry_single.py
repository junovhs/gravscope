import csv,json,hashlib,subprocess,concurrent.futures
from pathlib import Path
from urllib.parse import urlencode
rr={r['id']:r for r in csv.DictReader(open('in/anchors.csv'))}
def get(x):
 aid,b=x;r=rr[aid]
 u='https://grizli-cutout.herokuapp.com/thumb?'+urlencode(dict(ra=r['ra'],dec=r['dec'],size='2.7',filters=b+'-clear',output='fits_weight'))
 p=Path(f'in/{aid}-band-{b}.fits')
 cp=subprocess.run(['curl','-4LsS','--connect-timeout','8','--max-time','30','-w','%{http_code} %{size_download}','-o',str(p),u],capture_output=True,text=True)
 data=p.read_bytes() if p.exists() else b''
 return dict(id=aid,kind=f'one-{b}',url=u,http=cp.stdout,error=cp.stderr.strip(),sha256=hashlib.sha256(data).hexdigest() if data else None,preview=str(data[:80]))
jobs=[(a,b) for a in ['UDS-60476','UDS-96334'] for b in ['f444w','f277w','f150w']]
with concurrent.futures.ThreadPoolExecutor(3) as ex:
 R=list(ex.map(get,jobs))
Path('in/single-receipts.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in R))
print(*R,sep='\n')
