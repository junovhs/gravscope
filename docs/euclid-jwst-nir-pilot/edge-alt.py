import concurrent.futures as cf, json, numpy as np
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
import importlib.util
s=importlib.util.spec_from_file_location("h","published-edge-helper.py");h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
D=json.load(open('../gravscope-agent-euclid-rank/crossmatch-eclipse-final.json'))['wide']['matches']
v=next(q for q in D if q['eclipse']['Unique_Identifier']=='EUCL-DR1-L009851')
r=v['eclipse']; ra,dec=float(r['RA_obj']),float(r['DEC_obj'])
Path('stamps').mkdir(exist_ok=True)
BANDS=('F115W','F150W','F200W','F277W','F300M','F335M','F356W','F410M','F444W')
jobs=[(list(v['obs_list'][b]).index(rw),b,ra,dec,rw) for b in BANDS for rw in v['obs_list'][b]]
def acquire(j):
 i,b,a,d,rw=j
 return h.aws((f'L009851-dither{i}',b,a,d,rw))
def tangent(o,f):
 # label relative offsets using ICRS tangent approximation at this few-arcsec scale
 with fits.open(o['file']) as hd:
  a=hd[0].data; w=WCS(hd[0].header).celestial
  x,y=w.world_to_pixel_values(ra+f[0]/(3600*np.cos(np.deg2rad(dec))),dec+f[1]/3600)
  x,y=np.rint(x).astype(int),np.rint(y).astype(int)
  isin=(x>=0)&(x<a.shape[1])&(y>=0)&(y<a.shape[0]); m=np.zeros(isin.shape,bool)
  q=a[y[isin],x[isin]]
  m[isin]=np.isfinite(q)&(q!=0)
  return m
with cf.ThreadPoolExecutor(max_workers=6) as e:
 out=list(e.map(acquire,jobs))
Path('edge-all-receipts.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n')
p=np.linspace(-2,2,81);x,y=np.meshgrid(p,p);f=np.stack((x,y));k=x*x+y*y<=4;reg={'circle2as':k,'south_quadrant':k&(y<-.25)&(abs(x)<=-y),'west_quadrant':k&(x<-.25)&(abs(y)<=-x),'sw_outer':k&(x<-.25)&(y<-.25)&(x*x+y*y>.6**2)}
print('jobs',len(jobs),'ok',sum('file' in i for i in out))
d={}
for b in BANDS:
 os=[z for z in out if z['band']==b and 'file' in z]; m=[tangent(o,f) for o in os];old=m[0] if m else np.zeros_like(x,bool);un=np.logical_or.reduce(m) if m else old
 d[b]={'valid_dithers':len(m),'n_dithers':len(v['obs_list'][b]),'first':{p:round(float(old[q].mean()),5) for p,q in reg.items()},'union':{p:round(float(un[q].mean()),5) for p,q in reg.items()}}
 np.savez_compressed(f'edge-valid-{b}.npz',east=x,north=y,per_dither=np.array(m),mask=un)
Path('edge-validities.json').write_text(json.dumps(d,indent=2)+'\n');print(d)
