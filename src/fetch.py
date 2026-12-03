import sys,subprocess,concurrent.futures, pathlib
from xml.etree import ElementTree as E
from urllib.parse import quote
base='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
fields=sys.argv[1:]
jobs=[]
for fld in fields:
 d=pathlib.Path(fld);d.mkdir(exist_ok=True)
 txt=subprocess.check_output(['curl','-fsSL','--max-time','25',base+'?list-type=2&prefix='+quote(fld+'/')])
 items=[a.findtext('{*}Key') for a in E.fromstring(txt).findall('.//{*}Contents')]
 for k in items:
  n=k.rsplit('/',1)[-1]
  if n.endswith(('master.fits','master_eazy.zout','F150W_drz_sci.fits','F356W_drz_sci.fits','F277W_drz_sci.fits','_hr.png')):
   if 'F277W' in n and fld!=fields[0]:continue
   jobs.append((k,d/n))
def get(v):
 k,p=v
 if not p.exists() or p.stat().st_size==0:
  t=p.with_name(p.name+'.tmp')
  subprocess.run(['curl','-fsSL','--retry','1','--max-time','150',base+quote(k,safe='/'),'-o',str(t)],check=True); t.rename(p)
 print(p,p.stat().st_size,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for result in ex.map(get,jobs):pass
