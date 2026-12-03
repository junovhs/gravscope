from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import io,json,hashlib
from astropy.io import fits
from astropy.wcs import WCS
from astropy.nddata import Cutout2D
from astropy.coordinates import SkyCoord
from astropy import units as u
S=json.loads(Path('sample.json').read_text());I=list(Path('patches').glob('*.fits'))
R=list(Path('stamps').glob('*.fits'))
@lru_cache()
def read(f):
 d,h=fits.getdata(f,header=True);w=WCS(h).celestial
 return d,w,h
manifest=[]
for kind in ('NIR','VIS'):
 with ZipFile('euclid-'+kind+'-native-stamps.zip','w',compression=ZIP_DEFLATED,compresslevel=5) as Z:
  r=[]
  for j,a in enumerate(S['red' if kind=='NIR' else 'controls'],1):
   t=a['host'];pos=SkyCoord(float(t['ra'])*u.deg,float(t['dec'])*u.deg)
   for f in I:
    try:
     D,W,H=read(f)
     k=Cutout2D(D,pos,6.75*u.arcsec,wcs=W,mode='trim',copy=True);head=k.wcs.to_header();head['BUNIT']=H.get('BUNIT',''); 
     buf=io.BytesIO();fits.writeto(buf,k.data,head,checksum=True); data=buf.getvalue(); fname=f'{j:02}-{f.name}'; Z.writestr(fname,data)
     r.append(dict(source_file=f.name,filename=fname,native_shape=list(k.data.shape),host_xy_in_original=list(k.input_position_original),sha256=hashlib.sha256(data).hexdigest()))
    except Exception as e:r.append(dict(source_file=f.name,error=repr(e)))
  manifest+=r; Z.writestr('receipt.json',json.dumps(r,default=float,indent=2)+'\n')
with ZipFile('l009851-native-exposures.zip','w',compression=ZIP_DEFLATED,compresslevel=5) as Z:
 for f in R+list(Path().glob('L009851-dither*-*.npz')):
  Z.write(f,f.name)
 for f in ('edge-all-receipts.json','edge-f200w-dq-receipts.json','edge-f200w-storage-grid.npz','edge-f200w-residual-cube.npz','edge-f200w-residual-summary.json'):
  Z.write(f,f)
print('total native science+RMS height-width cutouts',len(manifest),'failed',sum('error' in q for q in manifest))
for p in Path().glob('*.zip'):
 with ZipFile(p) as f: print(p,len(f.namelist()),p.stat().st_size,f.testzip(),hashlib.sha256(p.read_bytes()).hexdigest())
