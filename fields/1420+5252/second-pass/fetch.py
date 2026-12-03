import concurrent.futures,hashlib,json,subprocess,xml.etree.ElementTree as E
from pathlib import Path
from urllib.parse import quote
tree=E.parse('both.xml')
db={}
bands=('F090W','F115W','F150W','F277W','F356W','F444W')
rms=('F150W','F277W','F356W')
for x in tree.findall('.//{*}Contents'):
 k=x.findtext('{*}Key'); f=k.rsplit('/',1)[-1]
 if k.startswith('beacon_1420p5252/') and (any(f.endswith(b+'_drz_sci.fits') for b in bands) or any(f.endswith(b+'_drz_rms.fits') for b in rms) or f.endswith(('master.fits','master_eazy.zout','master_eazy.fout'))):
  dest=Path('field')/f
 elif k.startswith('beacon_1420p5253/') and any(f.endswith(b+'_drz_rms.fits') for b in rms[1:]):
  dest=Path('neighbor')/f
 else:continue
 db[dest]=('https://beacon-jwst.s3.us-west-1.amazonaws.com/'+quote(k,safe='/'),int(x.findtext('{*}Size')))
def fetch(row):
 p,(u,sz)=row;t=p.with_suffix('.partial')
 if not p.exists() or p.stat().st_size!=sz:
  subprocess.run(['curl','-fsSL','--retry','2','--retry-all-errors','--connect-timeout','8','--max-time','100',u,'-o',str(t)],check=True)
  assert t.stat().st_size==sz,(str(p),t.stat().st_size,sz)
  t.rename(p)
 with p.open('rb') as h:sha=hashlib.file_digest(h,'sha256').hexdigest()
 print(str(p),sz,sha,flush=True)
 return dict(file=str(p),url=u,bytes=sz,sha256=sha)
with concurrent.futures.ThreadPoolExecutor(10) as e:rows=list(e.map(fetch,db.items()))
Path('native-inputs.json').write_text(json.dumps(rows,indent=2)+'\n')
