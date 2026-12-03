import hashlib, json, subprocess, concurrent.futures
from pathlib import Path
from xml.etree import ElementTree as E
from urllib.parse import quote
BASE='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
p=Path('field')
ks=[(a.findtext('{*}Key'),int(a.findtext('{*}Size'))) for a in E.parse('manifest.xml').findall('.//{*}Contents')]
def fetch(q):
 k,n=q; out=p/k.rsplit('/',1)[-1]; url=BASE+quote(k,safe='/')
 if not out.exists():
  tmp=out.with_suffix(out.suffix+'.part')
  subprocess.run(['curl','-fsSL','--connect-timeout','12','--retry','2','--max-time','150',url,'-o',str(tmp)],check=True)
  assert tmp.stat().st_size==n
  tmp.rename(out)
 assert out.stat().st_size==n
 print(out,n,flush=True)
 with out.open('rb') as f: return dict(file=str(out),url=url,bytes=n,sha256=hashlib.file_digest(f,'sha256').hexdigest())
suffix=('F090W_drz_sci.fits','F115W_drz_sci.fits','F444W_drz_sci.fits','F150W_drz_sci.fits','F277W_drz_sci.fits','F356W_drz_sci.fits','master.fits','zout','.fout','F150W_drz_rms.fits','F277W_drz_rms.fits','F356W_drz_rms.fits','F200W_drz_sci.fits','F410M_drz_sci.fits')
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
 rows=list(ex.map(fetch,[q for q in ks if q[0].endswith(suffix)]))
Path('native-inputs.json').write_text(json.dumps(rows,indent=2))
