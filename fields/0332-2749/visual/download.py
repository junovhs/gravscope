from archive import *
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,warnings
warnings.filterwarnings('ignore')
D=json.loads(Path('headers.json').read_text())
Y0,Y1=900,3100
F='0332-2749'; G='0332-2745'; path=Path(F)
def get(job):
 key,y0,y1=job; f,b,k=key.split('/'); d=D[key]; h=fits.Header.fromstring(d['h'],sep='\n'); a,w,r=load(d['r']['url'],y0,y1,workers=3,pre=(h,d['off'],d['r']))
 wh=w.to_header(relax=True); wh['YORIGIN']=y0; wh['DRZSRC']=f; 
 for name in ('BUNIT','PHOTMJSR','PIXAR_SR','FILTER','TELESCOP','INSTRUME','MJD-OBS'):
  if name in h: wh[name]=h[name]
 out=path/f'{f}_NIRCAM_{b}_drz_{k}.fits'
 fits.PrimaryHDU(a,wh).writeto(out,overwrite=True)
 r.update(path=str(out),sha256_native_crop=sha256(out.read_bytes()).hexdigest())
 Path(f'{f}-{b}-{k}-receipt.json').write_text(json.dumps(r,indent=2))
def record():
 out=[]
 for p in sorted(Path('.').glob('0332-*-receipt.json')):
  if 'pinned' not in p.name: out.append(json.loads(p.read_text()))
 return out
if sys.argv[1]=='rank':
 jobs=[(f'{F}/{b}/{k}',Y0,Y1) for k in ('sci','rms') for b in ('F150W','F277W','F356W')]
elif sys.argv[1]=='north':
 south=WCS(fits.Header.fromstring(D[f'{F}/F356W/sci']['h'],sep='\n'))
 north=WCS(fits.Header.fromstring(D[f'{G}/F356W/sci']['h'],sep='\n'))
 wx,wy=north.world_to_pixel_values(*south.pixel_to_world_values([0,9811,0,9811],[Y0,Y0,Y1-1,Y1-1]))
 a=max(0,int(np.floor(min(wy)))-3);z=min(north.pixel_shape[1],int(np.ceil(max(wy)))+4)
 print('neighboring projected bounds',wx.tolist(),wy.tolist(),a,z,flush=True)
 jobs=[(f'{G}/{b}/rms',a,z) for b in ('F356W','F444W')] if z>a else []
else: raise ValueError(sys.argv[1])
with ThreadPoolExecutor(4) as e: list(e.map(get,jobs))
