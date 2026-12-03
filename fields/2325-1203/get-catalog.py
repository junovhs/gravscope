from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,hashlib,json
from xml.etree import ElementTree as E
from urllib.parse import quote
base='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
entries=[(r.findtext('{*}Key'),int(r.findtext('{*}Size'))) for r in E.parse('manifest.xml').findall('.//{*}Contents')]
def get(q):
 k,n=q; p=Path(k.rsplit('/',1)[-1]); url=base+quote(k,safe='/')
 if not p.exists():
  p2=Path(str(p)+'.part');subprocess.run(['curl','-fsS','--retry','2','--connect-timeout','8','-m','45',url,'-o',str(p2)],check=True)
  assert p2.stat().st_size==n;p2.rename(p)
 with p.open('rb') as f: return dict(path=str(p),url=url,size=n,sha256=hashlib.file_digest(f,'sha256').hexdigest())
with ThreadPoolExecutor(2) as e: s=list(e.map(get,[q for q in entries if q[0].endswith(('master.fits','zout'))]))
Path('catalog-receipt.json').write_text(json.dumps(s,indent=2))
