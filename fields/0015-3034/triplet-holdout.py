import json,itertools
from pathlib import Path
from astropy.io import fits
from astropy.coordinates import SkyCoord
from lenstronomy.LensModel.Profiles.sie import SIE
import numpy as np
T=fits.getdata(next(Path('0015-3034').glob('*master.fits')),1);I={int(x):j for j,x in enumerate(T['id'])}
C=SkyCoord(T['ra'].astype(float),T['dec'].astype(float),unit='deg'); N=60000
R=np.random.default_rng(5505); X,Y=np.clip(R.normal(0,.033,(2,N)),-.08,.08)
e=R.uniform(0,.25,N); t=R.uniform(0,np.pi,N); g=R.uniform(0,.14,N); v=R.uniform(0,np.pi,N)
e1,e2=e*np.cos(2*t),e*np.sin(2*t);g1,g2=g*np.cos(2*v),g*np.sin(2*v)
L=SIE(NIE=False)
d=lambda x,y:(np.asarray(L.derivatives(x,y,1.,e1,e2,X,Y)),np.array([x-g1*x-g2*y,y-g2*x+g1*y]))
p=lambda V,b:V[1]-b*V[0]
def parity(x,y,b):
 e=.001
 u=(p(d(x+e,y),b)-p(d(x-e,y),b))/(2*e);v=(p(d(x,y+e),b)-p(d(x,y-e),b))/(2*e)
 return u[0]*v[1]-u[1]*v[0]
out=[]
for H,IDs in [(9760,(9767,9795,9861)),(10240,(10484,10642,10494))]:
 A={}
 for k in IDs:
  x,y=C[I[H]].spherical_offsets_to(C[I[k]])
  A[k]=(x.arcsec,y.arcsec)
 P={i:d(*xy) for i,xy in A.items()}
 for fit in itertools.combinations(IDs,2):
  i,j=fit;k=next(x for x in IDs if x not in fit)
  f=P[i][0]-P[j][0];v=P[i][1]-P[j][1];b=np.sum(f*v,axis=0)/np.sum(f*f,axis=0)
  er=np.linalg.norm(v-b*f,axis=0)
  p1,p2=p(P[i],b),p(P[j],b);s=.5*(p1+p2);h=np.linalg.norm(s-p(P[k],b),axis=0)
  f1=parity(*A[i],b);f2=parity(*A[j],b)
  q=(er<.035)&(b>=.10)&(b<=3.2)&(f1*f2<0)
  jbest=np.argmin(np.where(q,h,np.inf))
  z=dict(host=H,fit=list(fit),heldout=k,draws=N,n_train_pass=int(q.sum()),min_holdout=float(h[jbest]) if q.any() else None,n_holdout_035=int(np.sum(q&(h<.035))),n_holdout_080=int(np.sum(q&(h<.08))),offsets=A)
  print(z,flush=True);out.append(z)
Path('heldout-triplets.json').write_text(json.dumps(out,indent=2)+'\n')
