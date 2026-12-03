import concurrent.futures,subprocess,xml.etree.ElementTree as E
from pathlib import Path
from urllib.parse import quote
tree=E.parse('0860.xml')
db={}
for x in tree.findall('.//{*}Contents'):
 k=x.findtext('{*}Key'); f=k.rsplit('/',1)[-1]
 if (f.endswith('_drz_sci.fits') and any(b+'_drz' in f for b in ['F115W','F150W','F090W','F277W','F356W','F444W'])) or f.endswith(('master.fits','master_eazy.zout')):
  db[f]=('https://beacon-jwst.s3.us-west-1.amazonaws.com/'+quote(k,safe='/'),int(x.findtext('{*}Size')))
def fetch(row):
 f,(u,sz)=row;p=Path('field')/f;t=p.with_suffix('.partial')
 if not p.exists() or p.stat().st_size!=sz:
  subprocess.run(['curl','-fsSL','--retry','2','--retry-all-errors','--connect-timeout','8','--max-time','100',u,'-o',str(t)],check=True)
  assert t.stat().st_size==sz,(f,t.stat().st_size,sz)
  t.rename(p)
 print(f,sz,flush=True)
with concurrent.futures.ThreadPoolExecutor(8) as e:list(e.map(fetch,db.items()))
