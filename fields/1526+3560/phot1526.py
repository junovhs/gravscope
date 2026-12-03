"""Matched native circular apertures with an empirical blank-aperture residual scale."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import maximum_filter
z=json.load(open('native-receipt.json')); f=np.load('native.npz')
n=json.load(open('neighbors.json'))
D={s['id']:s for q in n.values() for s in q['neighbors']}
groups={'9252':(9252,9273,8981,9327,10890,9927),'20223':(20223,20672,21110,20256,21144,20226)}
def robust(x):
 med=np.median(x); return 1.4826*np.median(abs(x-med))
def aperture(a,R,x,y,r):
 Y,X=np.mgrid[:a.shape[0],:a.shape[1]]
 dr=np.hypot(X-R-x,Y-R-y)
 vis=np.isfinite(a)&(a!=0); aperture=dr<=r; sky=(dr>=12)&(dr<20)&vis
 if np.sum(aperture&vis)<.95*np.sum(aperture) or np.sum(sky)<75:return None
 return float(np.sum(a[aperture])-np.median(a[sky])*np.sum(aperture))
out={}
for k,o in z.items():
 t,B=k.split('_'); 
 if t not in groups:continue
 R=o['radius_pix'];a=f[k];marks={i:np.array(p) for i,p in o['marks'].items()}
 a0=np.nan_to_num(a); w=np.isfinite(a)&(a!=0)
 aa=np.nanmedian(a[w]); sig=robust(a[w]); bad=maximum_filter((a0>aa+12*sig)|~w,size=7)
 rng=np.random.default_rng(4296)
 xs=rng.uniform(-R+20,R-20,(2000,2)); d=np.min(np.linalg.norm(xs[:,None,:]-np.array(list(marks.values()))[None,:,:],axis=-1),axis=1); xs=xs[d>14]
 xs=xs[~bad[np.rint(xs[:,1]+R).astype(int),np.rint(xs[:,0]+R).astype(int)]][:220]
 for r in (4.5,6.5,8.5):
  vals=[aperture(a,R,x,y,r) for x,y in xs]
  vals=np.array([v for v in vals if v is not None]); 
  if len(vals)<20:continue
  e=robust(vals)
  m={}
  for i in groups[t]:
   if str(i) not in marks:continue
   v=aperture(a,R,*marks[str(i)],r)
   if v is not None:m[str(i)]=dict(flux=v,noise=e,snr=v/e,n_blank=len(vals))
  if t in m and m[t]['snr']>2:
   x=m[t]['flux']
   m['B_over_A']={i:[v['flux']/x,float(abs(e/x)*np.hypot(1,v['flux']/x))] for i,v in m.items() if i!=t}
  out[f'{k}_{r}']=m
Path('pixel-apertures.json').write_text(json.dumps(out,indent=2,allow_nan=False))
for k,m in out.items():
 if 'F444' in k or 'F356' in k:
  print(k,{i:np.round(o,2).tolist() for i,o in m.get('B_over_A',{}).items()})
