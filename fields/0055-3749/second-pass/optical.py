"""Independent DR10 cutout consistency check, not spectroscopy or unblended photometry."""
import json
from pathlib import Path
import numpy as np
from astropy.wcs import WCS
from astropy.io import fits
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter
from astropy.coordinates import SkyCoord
from PIL import Image,ImageDraw

root=Path('run');F=Path('external/legacy-dr10-griz-invvar.fits')
c=np.array([row[1:] for row in json.loads((root/'ratio-models.json').read_text())['coordinates']]);a=fits.open(F)
D,V=[h.data.astype(float) for h in a]
w=WCS(a[0].header,naxis=2)
pt=np.array(w.world_to_pixel(SkyCoord(c[:,0],c[:,1],unit='deg'))).T
Y,X=np.indices(D.shape[-2:]); x=X-pt[0,0];y=Y-pt[0,1]; rad=np.hypot(x,y)
hdu=a[0]; R={}
fig=Image.new('RGB',(4*224,224))
draw=ImageDraw.Draw(fig)
def gg(dx,dy,sig,q=1,t=0):
 u=np.cos(t)*dx+np.sin(t)*dy
 v=-np.sin(t)*dx+np.cos(t)*dy
 P=np.exp(-.5*((u/sig)**2+(v/(sig*q))**2))
 return P/P.sum()

for j,b in enumerate('griz'):
 dd=D[j];vv=V[j]
 hi=np.quantile(dd,.98);ff=np.clip(np.arcsinh((dd-np.median(dd))/hi*5)/np.arcsinh(5),0,1)
 fig.paste(Image.fromarray((255*ff[::-1]).astype('uint8')).resize((224,224)).convert('RGB'),(j*224,0))
 draw.text((j*224+5,8),f'DR10 {b}',fill='white')
 for k,(xp,yp) in enumerate(pt):
  p=j*224+(xp+.5)*3.5; q=(64-yp-.5)*3.5
  draw.ellipse((p-5,q-5,p+5,q+5),outline='#6dedf7' if not k else '#ffdb71')
 gen=np.column_stack([np.ones(X.size),x.ravel()/15,y.ravel()/15])
 valid=(rad<=15)&np.isfinite(dd)&np.isfinite(vv)&(vv>0)
 # Model envelope, with A/B neighborhoods masked during the independent host parametric step.
 notpair=np.ones_like(valid)
 for tx,ty in pt[1:]: notpair &= np.hypot(X-tx,Y-ty)>2.8
 sigs=np.sqrt(vv.ravel())
 yy=dd.ravel()
 def basis(h,width):
  dx=x-h[0];dy=y-h[1];q,pa=h[2:4]; core,env=h[4:6]
  P=[gg(dx,dy,core,q,pa),gg(dx,dy,env,q,pa),gg(dx,dy,width,1)]
  return np.column_stack([gen,*[p.ravel() for p in P]])
 def wf(A,mask):
  ii=mask.ravel(); W=A[ii]*sigs[ii,None]; yyw=yy[ii]*sigs[ii]
  inv=np.linalg.pinv(W,rcond=1e-8); pp=inv@yyw
  rr=yyw-W@pp
  uv=(X//3+1000*(Y//3)).ravel()[ii]
  zz=np.r_[tuple((inv[-2:,uv==bb]@rr[uv==bb])[None,:] for bb in np.unique(uv))]
  return pp,rr,zz.T@zz
 R[b]=[]
 for fwhm in (.75,.95,1.15,1.35,1.55):
  width=fwhm/(2.35482*.262)
  def fit(h):
   _,rr,_=wf(basis(h,width),valid&notpair)
   return rr@rr
  p=minimize(fit,[0,0,.75,.65,2.2,4.5],method='Powell',
    bounds=[(-.65,.65),(-.65,.65),(.35,1),(.15,1.2),(1.6,4),(3,8)],options={'maxiter':20})
  A=basis(p.x,width)
  spot=[gg(X-tx,Y-ty,width).ravel() for tx,ty in pt[1:]]
  wA=np.column_stack([A,*spot]); vals,rr,co=wf(wA,valid); ns=obj=rr@rr
  _,rr0,_=wf(A,valid)
  R[b].append(dict(fwhm_arcsec=fwhm,flux_nanomaggy=vals[-2:].tolist(),block_se_nanomaggy=np.sqrt(np.diag(co)).tolist(),
     objective_improvement=float(rr0@rr0-obj),hostshape=p.x.tolist()))
fig.save(root/'legacy-annotated.jpg',quality=90)
(ROOT:=root/'legacy-optical-check.json').write_text(json.dumps(dict(bands=R,optical_cutout_url='https://www.legacysurvey.org/viewer/fits-cutout?ra=13.889837265&dec=-37.825737&pixscale=0.262&size=64&layer=ls-dr10&bands=griz&invvar',coords=pt.tolist()),indent=2,allow_nan=False)+'\n')
for b,t in R.items():
 print(b,[(r['fwhm_arcsec'],[round(x,2) for x in np.array(r['flux_nanomaggy'])/np.array(r['block_se_nanomaggy'])],round(r['flux_nanomaggy'][1]/r['flux_nanomaggy'][0],3)) for r in t])
