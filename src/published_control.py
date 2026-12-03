"""Capability check: fit the published PEARLS positive using its supplied PSF/RMS.
Not a blind discovery/specificity test; visual masks use known arc geometry.
"""
import json, warnings
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve
from scipy.optimize import minimize,nnls
from astropy.io import fits
from model import sers,LM
warnings.filterwarnings('ignore')
if LM is None:raise RuntimeError('lenstronomy required')
root=Path('controls/extracted/PEARLS172239+655143')
d=[];err=[];psf=[]
bands=['F150W','F277W','F356W']
N=152; h=N//2; scale=.03
Y,X=np.indices((N,N))
x=(X-h-1)*scale; y=(Y-h-4)*scale
rad=np.hypot(x,y);OK=(rad<1.65); fgR=(rad<1.53)
for ax,ay,r in [(0.08,.96,.29),(-.93,-.31,.32),(.55,-.69,.34),(0.82,.42,.28)]:
 fgR&=np.hypot(x-ax,y-ay)>r
masks=[];fg=[]
def conv(q,p):return fftconvolve(q,p,mode='same')
for f in bands:
 p=root/f'L2_{f.lower()}.fits';a=fits.getdata(p,ext=1).astype(float); e=fits.getdata(p,ext=2).astype(float)
 m=len(a)//2;a=a[m-h:m+h,m-h:m+h];e=e[m-h:m+h,m-h:m+h]
 k=fits.getdata(root/f'{f}_psf_norm.fits').astype(float); k=np.nan_to_num(np.squeeze(k));k/=k.sum()
 use=OK&np.isfinite(a+e)&(e>0); floor=max(np.nanmedian(e[use])*.65,1e-14);e=np.maximum(e,floor)
 d.append(np.nan_to_num(a));err.append(e);psf.append(k);masks.append(use)
 def component(v):
  t,u,q,pa,re,n,q2,pa2,r2=v
  return np.stack([conv(sers(x,y,t,u,q,pa,re,n),k),conv(sers(x,y,t,u,q2,pa2,r2,1.),k),np.ones_like(x)],axis=-1)
 good=use&fgR
 def fgl(v,arr=False):
  comp=component(v);A=comp[good]/e[good,None];z=a[good]/e[good]
  aa=np.linalg.lstsq(A,z,rcond=None)[0]
  if np.any(aa[:2]<0):
   aa=nnls(A,z)[0]
  r0=z-A@aa
  if arr:return comp@aa
  return (np.sqrt(1+(r0/2.)**2)-1).sum()
 pp=minimize(fgl,[0,0,.77,.85,.22,2.1,.84,.90,.56],method='L-BFGS-B',bounds=[(-.13,.13),(-.13,.13),(.22,1),(-3.14,3.14),(.05,.85),(.5,4.8),(.35,1),(-3.14,3.14),(.12,1.45)],options={'maxiter':135,'ftol':3e-8})
 fg.append(fgl(pp.x,True));print(f,'foreground',round(pp.fun,2),np.round(pp.x,3),flush=True)
def fit(p,full=False):
 b,e1,e2,g1,g2,mx,my,bx,by,rs,q,phi=p
 if np.hypot(e1,e2)>.35 or np.hypot(g1,g2)>.23:return 2e6
 bx0,by0=LM.ray_shooting(x,y,[dict(theta_E=b,e1=e1,e2=e2,center_x=mx,center_y=my),dict(gamma1=g1,gamma2=g2,ra_0=0,dec_0=0)])
 ss=sers(bx0,by0,bx,by,q,phi,rs,1.); fun=0;pred=[]
 for k,D,E,M,G in zip(psf,d,err,masks,fg):
  An=conv(ss,k);A=An[M]/E[M];z=(D-G)[M]/E[M];an=max(A@z/(A@A+1e-20),0); rr=z-an*A
  fun+=rr@rr;pred.append(an*An)
 return (fun,pred) if full else fun
bounds=[(.45,1.35),(-.30,.30),(-.30,.30),(-.16,.16),(-.16,.16),(-.11,.11),(-.11,.11),(-.40,.40),(-.40,.40),(.028,.26),(.23,1.),(-3.14,3.14)]
rr=[]
for b,g1,g2 in [(.82,.05,0),(.97,.1,-.04),(1.1,-.08,.01),(.72,-.01,.04),(.94,-.1,0)]:
 p=[b,.05,-.04,g1,g2,0,0,.01,.04,.10,.7,.2]
 z=minimize(fit,p,method='L-BFGS-B',bounds=bounds,options={'maxiter':145,'maxls':35,'ftol':1e-8});rr.append(z)
 print('trial',round(z.fun,2),z.success,z.nit,np.round(z.x,3),flush=True)
g=min(rr,key=lambda q:q.fun);q,pred=fit(g.x,True)
print('best radius',g.x[0], 'reference radius 0.92',flush=True)
o=Path('results/controls')
(o/'pearls_fit.json').write_text(json.dumps(dict(reference_radius=.92,min_chi2=float(q),params=g.x.tolist(),runs=[dict(chi2=float(t.fun),ok=bool(t.success),params=t.x.tolist()) for t in rr]),indent=2))
np.savez_compressed(o/'pearls_fit.npz',bands=bands,x=x,y=y,data=d,foreground=fg,arc=pred,resid=np.array(d)-np.array(fg)-np.array(pred))
