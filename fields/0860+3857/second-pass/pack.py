from pathlib import Path
from hashlib import file_digest
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
P=Path('.'); A=Path('archive');A.mkdir(exist_ok=True)
def pack(name,files):
 p=A/(name+'.zip')
 with ZipFile(p,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
  for a in files:z.write(a,a.relative_to(P))
 with ZipFile(p) as z:
  assert z.testzip() is None
  n=len(z.namelist())
 with p.open('rb') as f:h=file_digest(f,'sha256').hexdigest()
 print(str(p),n,p.stat().st_size,h,flush=True)
 return p
oc=np.load('run/review-cutouts.npz')
def common():
 return [P/'repo-export'/'README.md',P/'repo-export'/'summary.json',P/'repo-export'/'native-inputs.json',P/'repo-export'/'evidence-sha256.txt',P/'0860.xml']
for i in range(3):
 a,b=i*28,(i+1)*28;q=A/f'84-cutouts-part-{i+1}.npz'
 np.savez_compressed(q,ids=oc['ids'][a:b],band_order=oc['band_order'],cutouts=oc['cutouts'][a:b])
 pics=[P/'run'/f'page-{n:02d}.jpg' for n in range(a//12,(b-1)//12+1)]
 pack(f'BEACON-0860p3857-L2-visual-{i+1}',[q]+pics+common())
p=P/'run';z=P/'run_clean';pa=P/'psf';pb=P/'psf_clean';rp=P/'repo-export'
pack('BEACON-0860p3857-L2-models',list(rp.iterdir())+
 [x for x in p.iterdir() if x.name.startswith('focused')]+list(z.glob('*.json'))+list(z.glob('*.npz'))+list(pa.glob('*.fits'))+list(pb.glob('*.fits')))
pack('BEACON-0860p3857-L2-hard-strata',common()+
 [x for x in p.iterdir() if x.name.startswith(('source-first','strata','scan-receipt','all-scores'))]+list((P/'field').glob('*.csv')))
