from pathlib import Path
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import json,csv,subprocess
n=json.load(open('neighbors.json')); ids=(1556,1602,1655,1605,1519,492,404,1860,1716)
D={v['id']:v for h in n.values() for v in h['neighbors']}
def check(i):
 p=Path(f'dawn-{i}.csv'); r=D[i]
 u='https://grizli-cutout.herokuapp.com/nirspec_extractions?'+urlencode({'coords':f'{r["ra"]:.8f},{r["dec"]:.8f}','size':5,'output':'csv'})
 s=subprocess.run(['curl','-fLsS','--retry','1','--connect-timeout','7','--max-time','20',u,'-o',str(p)],text=True,capture_output=True)
 if s.returncode:return dict(id=i,result='request error',url=u,error=s.stderr)
 raw=p.read_text()
 if raw.startswith('Nothing found for'):return dict(id=i,result='no v4 rows',url=u)
 return dict(id=i,result=list(csv.DictReader(raw.splitlines())),url=u)
with ThreadPoolExecutor(5) as ex: ret=list(ex.map(check,ids))
Path('dawn-2325-receipt.json').write_text(json.dumps(ret,indent=2))
for v in ret: print(v['id'],v['result'])
